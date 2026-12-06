# -*- coding: utf-8 -*-
"""plan_pb60 + 空窗期逐日探测: 正常条件不满足时, 按 (PB<70% 且 权利金≥40%) 每日探测开仓."""
import bisect
import datetime as dt
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC = 300000.0, 1000.0, 2.5, 0.50
START, END = "2015-03-02", "2026-11-27"
EXIT_BEFORE, WIDTH = 6, 0.1
NORM_PB, NORM_CREDIT = 0.60, 0.30
PROBE_PB, PROBE_CREDIT = 0.70, 0.40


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


def pick(by_exp, exp, d, S):
    cands = []
    for c in by_exp.get(exp, []):
        if c["side"] != "P" or c["list_date"] > d or c["expiry_date"] < d:
            continue
        cands.append((c, strike_on(c, d)))
    if len(cands) < 2:
        return None
    cands.sort(key=lambda x: x[1])
    c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
    lowers = [x for x in cands if x[1] < k1 - 1e-9]
    if not lowers:
        return None
    c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - WIDTH)))
    return c1, c2, k1, k2


def credit_ratio(by_exp, px, exp, d, S):
    got = pick(by_exp, exp, d, S)
    if not got:
        return None
    c1, c2, k1, k2 = got
    p1, p2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
    if p1 is None or p2 is None:
        return None
    u1, u2 = unit_on(c1, d), unit_on(c2, d)
    credit = p1 * u1 - p2 * u2
    width = abs(k1 - k2) * u1
    if width <= 0:
        return None
    return {"credit": credit, "ratio": credit / width, "c1": c1, "c2": c2, "k1": k1, "k2": k2}


def main():
    etf, by_exp, px, pb = load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= START]

    def pct(d, w=60, mo=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    def idx_of(e):
        return idx[e] if e in idx else len(cal) - 1

    cap = INITIAL
    eq, trades, rounds = [], [], []
    prev_exp = None
    for e in expiries:
        if e not in idx:
            break
        exit_i = idx[e] - EXIT_BEFORE
        start_day = cal[idx[START]] if prev_exp is None else (prev_exp if prev_exp in idx else None)
        if start_day is None or exit_i <= idx[start_day]:
            prev_exp = e
            continue
        exit_date = cal[exit_i]
        # 1) 正常条件: 在周期起点
        mode, entry, got = None, None, None
        p0 = pct(start_day)
        g0 = credit_ratio(by_exp, px, e, start_day, etf[start_day])
        if g0 and p0 is not None and p0 < NORM_PB and g0["ratio"] >= NORM_CREDIT:
            mode, entry, got = "正常", start_day, g0
        else:
            # 2) 逐日探测
            for j in range(idx[start_day] + 1, exit_i):
                d = cal[j]
                pd_ = pct(d)
                if pd_ is None or pd_ >= PROBE_PB:
                    continue
                g = credit_ratio(by_exp, px, e, d, etf[d])
                if g and g["ratio"] >= PROBE_CREDIT:
                    mode, entry, got = "探测", d, g
                    break
        if got:
            lots = int(FRAC * cap // MARGIN)
            if lots >= 1:
                c1, c2 = got["c1"], got["c2"]
                q1 = px.get((c1["security_id"], exit_date))
                q2 = px.get((c2["security_id"], exit_date))
                if q1 is None or q2 is None:
                    q1, q2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
                u1x, u2x = unit_on(c1, exit_date), unit_on(c2, exit_date)
                cost = q1 * u1x - q2 * u2x
                pnl_per = got["credit"] - cost - FEE * 4
                pnl = lots * pnl_per
                trades.append({"开仓日": entry, "平仓日": exit_date, "模式": mode,
                               "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                               "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                               "行权价": round(got["k1"], 3), "低腿": round(got["k2"], 3),
                               "组数": lots, "权利金(元/组)": round(got["credit"], 2),
                               "权利金/宽度": round(got["ratio"], 4),
                               "平仓成本(元/组)": round(cost, 2),
                               "手续费(元/组)": FEE * 4,
                               "盈亏(元)": round(pnl, 2), "开仓资金": round(cap, 2)})
                for j in range(idx[entry] + 1, exit_i + 1):
                    d = cal[j]
                    a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                    if a is None or b is None:
                        continue
                    val = a * unit_on(c1, d) - b * unit_on(c2, d)
                    eq.append([d, cap + lots * (got["credit"] - val)])
                rounds.append({"entry": entry, "exit": exit_date, "mode": mode, "lots": lots,
                               "pnl": round(pnl, 2), "cap": round(cap + pnl, 2),
                               "ratio": round(got["ratio"], 4)})
                cap += pnl
        prev_exp = e

    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    print("轮数 %d (正常 %d, 探测 %d) 期末 %.0f 年化 %.1f%% 回撤 %.1f%% (%.0f)" %
          (len(rounds), sum(1 for r in rounds if r["mode"] == "正常"),
           sum(1 for r in rounds if r["mode"] == "探测"), cap,
           ((cap / INITIAL) ** (1 / 11.74) - 1) * 100, ddp * 100, dd))
    print("探测轮:", [(r["entry"], round(r["ratio"], 2), r["pnl"]) for r in rounds if r["mode"] == "探测"])
    json.dump({"rounds": rounds, "trades": trades, "final": cap,
               "cagr": (cap / INITIAL) ** (1 / 11.74) - 1, "dd": dd, "ddp": ddp,
               "equity": eq},
              open(os.path.join(OUT, "fallback_probe.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
