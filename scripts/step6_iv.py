# -*- coding: utf-8 -*-
"""Download QVIX and compute a self-built 30-day ATM implied-vol series.

1) QVIX: 50ETF option volatility index from optbbs (daily open/high/low/close),
   available 2015-02-09 onward, but the source lags a few days.
2) ATM IV: computed from our own option chain - for each trading day take the two
   nearest expiries (>7 days), solve Black-Scholes IV at the ATM strike for both
   the call and the put, average them, then interpolate to a constant 30-day
   maturity in variance space.
"""
import csv
import datetime as dt
import json
import math
import os
import sqlite3

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "output")


# ---------------------------------------------------------------- normal cdf
def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_price(S, K, T, sigma, kind):
    if T <= 0 or sigma <= 0:
        return max(0.0, (S - K) if kind == "C" else (K - S))
    d1 = (math.log(S / K) + 0.5 * sigma * sigma * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if kind == "C":
        return S * ncdf(d1) - K * ncdf(d2)
    return K * ncdf(-d2) - S * ncdf(-d1)


def implied_vol(price, S, K, T, kind):
    if price <= 0 or T <= 0:
        return None
    intrinsic = max(0.0, (S - K) if kind == "C" else (K - S))
    if price <= intrinsic * 0.999:
        return None
    lo, hi = 0.005, 4.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if bs_price(S, K, T, mid, kind) > price:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- qvix
def fetch_qvix():
    url = "http://1.optbbs.com/d/csv/d/k.csv"
    r = requests.get(url, timeout=60)
    r.encoding = "gbk"
    lines = r.text.splitlines()
    rows = []
    for line in lines[1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        try:
            y, mo, dd = parts[0].split("/")
            d = "%04d-%02d-%02d" % (int(y), int(mo), int(dd))
            dt.date.fromisoformat(d)
        except ValueError:
            continue
        try:
            o, h, l, c = (float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4]))
        except ValueError:
            continue
        if c > 0:
            rows.append({"trade_date": d, "open": o, "high": h, "low": l, "close": c})
    return rows


# ---------------------------------------------------------------- atm iv
def load_chain():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    prices = {}
    for r in con.execute("SELECT security_id, trade_date, close FROM option_daily "
                         "WHERE close IS NOT NULL AND qc_flag='close_missing'=0"):
        pass
    prices = {}
    cur = con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL")
    for sid, d, c in cur:
        prices[(sid, d)] = c
    con.close()
    return etf, contracts, prices


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def build_atm_iv():
    etf, contracts, prices = load_chain()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    calendar = sorted(etf)
    out = []
    for d in calendar:
        S = etf[d]
        date = dt.date.fromisoformat(d)
        # 两个最近的、剩余期限 > 7 天的到期月
        exps = [e for e in sorted(by_exp) if (dt.date.fromisoformat(e) - date).days > 7]
        if len(exps) < 2:
            continue
        points = []
        for e in exps[:4]:
            T = (dt.date.fromisoformat(e) - date).days / 365.0
            cands = [c for c in by_exp[e]
                     if c["list_date"] <= d <= c["expiry_date"]]
            if not cands:
                continue
            # ATM = 行权价最接近标的收盘价的档位; 同一行权价的认购+认沽都取, 有哪个用哪个
            by_strike = {}
            for c in cands:
                by_strike.setdefault(round(strike_on(c, d), 4), []).append(c)
            K = min(by_strike, key=lambda k: abs(k - S))
            ivs = []
            for c in by_strike[K]:
                px = prices.get((c["security_id"], d))
                if px is None:
                    continue
                iv = implied_vol(px, S, K, T, c["side"])
                if iv and 0.01 < iv < 3.0:
                    ivs.append(iv)
            if ivs:
                points.append((T, sum(ivs) / len(ivs)))
        if len(points) < 2:
            continue
        points.sort()
        points = points[:2]          # 只用最近的两个有效到期月
        target = 30 / 365.0
        t1, v1 = points[0]
        t2, v2 = points[1]
        if t2 > t1 and t1 <= target <= t2:
            w = (target - t1) / (t2 - t1)
            iv30 = math.sqrt((1 - w) * v1 * v1 + w * v2 * v2)
        else:
            iv30 = v1 if target < t1 else v2
        out.append({"trade_date": d, "iv30": round(iv30, 6),
                    "t1": round(points[0][0], 4), "iv1": round(points[0][1], 6),
                    "t2": round(points[-1][0], 4), "iv2": round(points[-1][1], 6)})
    return out


def main():
    os.makedirs(RAW, exist_ok=True)
    qvix = fetch_qvix()
    with open(os.path.join(RAW, "qvix_daily.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["trade_date", "open", "high", "low", "close"])
        w.writeheader()
        w.writerows(qvix)
    print("QVIX rows:", len(qvix), qvix[0]["trade_date"], "->", qvix[-1]["trade_date"])

    iv = build_atm_iv()
    with open(os.path.join(RAW, "iv_atm_30d.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(iv[0].keys()))
        w.writeheader()
        w.writerows(iv)
    print("ATM IV rows:", len(iv), iv[0]["trade_date"], "->", iv[-1]["trade_date"])

    # 存进数据库
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS iv_qvix;
    CREATE TABLE iv_qvix (
        trade_date TEXT PRIMARY KEY,   -- 交易日
        open REAL, high REAL, low REAL, close REAL
    );
    DROP TABLE IF EXISTS iv_atm;
    CREATE TABLE iv_atm (
        trade_date TEXT PRIMARY KEY,   -- 交易日
        iv30 REAL,                     -- 自建 30 日 ATM 隐含波动率(小数, 0.18 = 18%)
        t1 REAL, iv1 REAL, t2 REAL, iv2 REAL   -- 近月/次近月的期限(年)与 IV
    );
    """)
    cur.executemany("INSERT OR REPLACE INTO iv_qvix VALUES (?,?,?,?,?)",
                    [(r["trade_date"], r["open"], r["high"], r["low"], r["close"]) for r in qvix])
    cur.executemany("INSERT OR REPLACE INTO iv_atm VALUES (?,?,?,?,?,?)",
                    [(r["trade_date"], r["iv30"], r["t1"], r["iv1"], r["t2"], r["iv2"]) for r in iv])
    con.commit()

    # 对比
    q = {r["trade_date"]: r["close"] / 100.0 for r in qvix}
    a = {r["trade_date"]: r["iv30"] for r in iv}
    common = sorted(set(q) & set(a))
    diffs = [a[d] - q[d] for d in common]
    mean_diff = sum(diffs) / len(diffs)
    mq = sum(q[d] for d in common) / len(common)
    ma = sum(a[d] for d in common) / len(common)
    cov = sum((q[d] - mq) * (a[d] - ma) for d in common) / len(common)
    sdq = (sum((q[d] - mq) ** 2 for d in common) / len(common)) ** 0.5
    sda = (sum((a[d] - ma) ** 2 for d in common) / len(common)) ** 0.5
    corr = cov / (sdq * sda)
    print(f"共同交易日 {len(common)}; 平均差 (自建-QVIX) {mean_diff*100:+.2f}pp; "
          f"相关 {corr:.4f}; 自建均值 {ma*100:.1f}% QVIX 均值 {mq*100:.1f}%")
    print("自建 IV 范围:", round(min(a.values()) * 100, 1), "~", round(max(a.values()) * 100, 1), "%")
    print("最新 自建:", iv[-1])
    print("最新 QVIX:", qvix[-1])
    con.close()


if __name__ == "__main__":
    main()
