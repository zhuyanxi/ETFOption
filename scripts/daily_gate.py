# -*- coding: utf-8 -*-
"""日频探测 PB 分位: 空仓期一旦分位<60% 立即开仓, 不再等下一个到期日."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC = 300000.0, 1000.0, 2.5, 0.50
START, END = "2015-03-02", "2026-11-27"
EXIT_BEFORE, WIDTH, MIN_CREDIT = 6, 0.1, 0.30


def load():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    px = {}
    for sid, d, c in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
        px[(sid, d)] = c
    pb = [(r["trade_date"], r["pb"]) for r in
          con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    return etf, by_exp, px, pb


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def unit_on(c, d):
    if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
        return 10000.0
    return 10000.0 if d < c["adjust_date"] else 10000.0 * (c["strike"] / c["strike_after_adjust"])


class Gate:
    """日频 PB 分位: 月末 PB × (ETF 当日 / ETF 月末), 再在最近 60 个月末值里排名."""

    def __init__(self, etf, pb):
        self.cal = sorted(etf)
        self.etf = etf
        self.me = [d for d, _ in pb]
        self.vals = [v for _, v in pb]

        def last_td(d):
            i = bisect.bisect_right(self.cal, d) - 1
            return self.cal[i] if i >= 0 else None
        self.month_end_td = [last_td(d) for d in self.me]

    def pct(self, d, window=60, min_obs=24):
        i = bisect.bisect_right(self.me, d) - 1
        if i < 0 or self.vals[i] is None:
            return None
        base_td = self.month_end_td[i]
        if base_td is None or self.etf.get(base_td) in (None, 0):
            return None
        v = self.vals[i] * self.etf[d] / self.etf[base_td]
        lo = max(0, i - window + 1)
        hist = [x for x in self.vals[lo:i + 1] if x is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for x in hist if x < v) / len(hist)

    def pct_monthly(self, d, window=60, min_obs=24):
        i = bisect.bisect_right(self.me, d) - 1
        if i < 0 or self.vals[i] is None:
            return None
        hist = [x for x in self.vals[max(0, i - window + 1):i + 1] if x is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for x in hist if x < self.vals[i]) / len(hist)


def find_expiry(cal, idx, expiries, day, need_days=EXIT_BEFORE):
    """最近一个到期日, 使得 到期日-N 个交易日 > day; 到期日超出数据则截断到最后一天"""
    last = cal[-1]
    for e in expiries:
        if e <= day:
            continue
        if e in idx:
            j = idx[e] - need_days
            if j > idx[day]:
                return e, cal[j]
        elif e > last and last > day:
            return e, last
    return None, None


def open_round(by_exp, px, exp, entry, exit_date):
    S = px.get(("__etf__", entry))
    return None


def main():
    etf, by_exp, px, pb = load()
    gate = Gate(etf, pb)
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e in idx]

    def pct_m(d):
        p = gate.pct_monthly(d)
        return 0.5 if p is None else p

    def pct_d(d):
        p = gate.pct(d)
        return 0.5 if p is None else p

    def try_open(entry, exp, exit_date):
        """返回 round dict 或 None"""
        S = etf[entry]
        cands = []
        for c in by_exp.get(exp, []):
            if c["side"] != "P" or c["list_date"] > entry or c["expiry_date"] < entry:
                continue
            cands.append((c, strike_on(c, entry)))
        if len(cands) < 2:
            return None
        c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
        lowers = [x for x in cands if x[1] < k1 - 1e-9]
        if not lowers:
            return None
        c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - WIDTH)))
        p1, p2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
        if p1 is None or p2 is None:
            return None
        u1, u2 = unit_on(c1, entry), unit_on(c2, entry)
        credit = p1 * u1 - p2 * u2
        width = abs(k1 - k2) * u1
        if width > 0 and credit < MIN_CREDIT * width:
            return None
        q1, q2 = px.get((c1["security_id"], exit_date)), px.get((c2["security_id"], exit_date))
        if q1 is None or q2 is None:
            return None
        u1x, u2x = unit_on(c1, exit_date), unit_on(c2, exit_date)
        cost = q1 * u1x - q2 * u2x
        pnl = credit - cost - FEE * 4
        daily = []
        for i in range(idx[entry] + 1, idx[exit_date] + 1):
            d = cal[i]
            a, b = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
            if a is None or b is None:
                continue
            daily.append([d, (a * unit_on(c1, d) - b * unit_on(c2, d)) - credit])
        return {"entry": entry, "exit": exit_date, "expiry": exp, "K1": k1, "K2": k2,
                "credit": round(credit, 2), "pnl_per": round(pnl, 2),
                "daily": [[d, -v] for d, v in daily], "S": S, "Sx": etf[exit_date]}

    def run(mode):
        """mode: monthly = 只在到期日开仓(基准); mid = 到期日被闸门挡住时逐日探测; daily = 空仓就逐日探测"""
        cap = INITIAL
        eq = []
        rounds = []
        day_i = idx[START]
        while day_i < len(cal) - 1:
            d = cal[day_i]
            p = pct_m(d) if mode == "monthly" else pct_d(d)
            if p >= 0.6:
                day_i += 1
                continue
            exp, exit_date = find_expiry(cal, idx, expiries, d)
            if exp is None:
                break
            r = try_open(d, exp, exit_date)
            if r is None:
                day_i += 1
                continue
            lots = int(FRAC * cap // MARGIN)
            if lots < 1:
                day_i += 1
                continue
            for dd, cum in r["daily"]:
                eq.append([dd, cap + lots * cum])
            pnl = lots * r["pnl_per"]
            r["lots"] = lots
            r["pnl"] = pnl
            r["cap_before"] = cap
            rounds.append(r)
            cap += pnl
            # 下一轮入口: monthly 模式等到期日再判断; 其他模式平仓次日继续探测
            if mode == "monthly":
                day_i = idx[exp]
            else:
                day_i = idx[r["exit"]] + 1
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        yrs = (dt.date.fromisoformat(rounds[-1]["exit"]) - dt.date.fromisoformat(rounds[0]["entry"])).days / 365.25
        return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
                "rounds": len(rounds), "years": yrs, "equity": eq,
                "detail": [{k: v for k, v in r.items() if k not in ("daily",)} for r in rounds]}

    out = {}
    for mode in ("monthly", "mid", "daily"):
        s = run(mode)
        out[mode] = s
        print("%-8s 期末%11.0f 年化%6.1f%% 回撤%5.1f%% (%10.0f) 轮数%3d 平均持有%.0f天"
              % (mode, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"], s["rounds"],
                 sum((dt.date.fromisoformat(r["exit"]) - dt.date.fromisoformat(r["entry"])).days
                     for r in s["detail"]) / s["rounds"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "daily_gate.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "daily_gate_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
