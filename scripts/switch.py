# -*- coding: utf-8 -*-
"""PB 分位决定方向: PB<60% 卖认沽价差, PB>=60% 改卖认购价差."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC, MAX_LOTS = 300000.0, 1000.0, 2.5, 0.5, 1200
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
    pb = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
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


def pick(by_exp, exp, d, S, side):
    cands = []
    for c in by_exp.get(exp, []):
        if c["side"] != side or c["list_date"] > d or c["expiry_date"] < d:
            continue
        cands.append((c, strike_on(c, d)))
    if len(cands) < 2:
        return None
    c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
    if side == "P":
        others = [x for x in cands if x[1] < k1 - 1e-9]
        if not others:
            return None
        c2, k2 = min(others, key=lambda x: abs(x[1] - (k1 - WIDTH)))
    else:
        others = [x for x in cands if x[1] > k1 + 1e-9]
        if not others:
            return None
        c2, k2 = min(others, key=lambda x: abs(x[1] - (k1 + WIDTH)))
    return c1, c2, k1, k2


def run_spread(etf, by_exp, px, side, start=START, end=END, min_credit=MIN_CREDIT):
    """月度滚动; 返回 rounds (与 backtest.py 兼容的字段)."""
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e in idx and e <= end]
    entry_i = next(i for i, d in enumerate(cal) if d >= start)
    entry = cal[entry_i]
    out = []
    for exp in expiries:
        exit_i = idx[exp] - EXIT_BEFORE
        if exp <= entry or exit_i <= idx[entry]:
            continue
        exit_date = cal[exit_i]
        S = etf[entry]
        got = pick(by_exp, exp, entry, S, side)
        if not got:
            entry = exp
            continue
        c1, c2, k1, k2 = got
        p1, p2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
        if p1 is None or p2 is None:
            entry = exp
            continue
        u1, u2 = unit_on(c1, entry), unit_on(c2, entry)
        credit_y = p1 * u1 - p2 * u2
        width_y = abs(k1 - k2) * u1
        if width_y > 0 and credit_y < min_credit * width_y:
            entry = exp
            continue
        q1, q2 = px.get((c1["security_id"], exit_date)), px.get((c2["security_id"], exit_date))
        if q1 is None or q2 is None:
            entry = exp
            continue
        u1x, u2x = unit_on(c1, exit_date), unit_on(c2, exit_date)
        cost_y = q1 * u1x - q2 * u2x
        pnl_y = credit_y - cost_y - FEE * 4
        daily = []
        for i in range(idx[entry] + 1, idx[exit_date] + 1):
            d = cal[i]
            a, b = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
            if a is None or b is None:
                continue
            daily.append([d, (a * unit_on(c1, d) - b * unit_on(c2, d)) - credit_y])
        out.append({"entry_date": entry, "exit_date": exit_date, "expiry_date": exp,
                    "atm_strike": k1, "long_strike": k2, "side": side,
                    "credit_yuan": round(credit_y, 2), "cost_yuan": round(cost_y, 2),
                    "pnl_yuan": round(pnl_y, 2), "quality": round(credit_y / width_y, 4),
                    "underlying": S, "underlying_exit": etf[exit_date],
                    "_daily": [[d, -v] for d, v in daily]})
        entry = exp
    return out


def sim(rounds, frac=FRAC, max_lots=MAX_LOTS):
    cap = INITIAL
    eq = []
    rows = []
    for r in rounds:
        lots = min(int(frac * cap // MARGIN), max_lots)
        if lots < 1:
            rows.append({"entry": r["entry_date"], "lots": 0, "pnl": 0.0, "cap": cap})
            continue
        for d, cum in r["_daily"]:
            eq.append([d, cap + lots * cum])
        pnl = lots * r["pnl_yuan"]
        rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "side": r["side"],
                     "lots": lots, "pnl": round(pnl, 2), "cap": round(cap + pnl, 2),
                     "quality": r["quality"]})
        cap += pnl
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    yrs = (dt.date.fromisoformat(rounds[0]["entry_date"]) and
           (dt.date.fromisoformat(rounds[-1]["exit_date"]) - dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25)
    return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
            "years": yrs, "rows": rows, "equity": eq}


def main():
    etf, by_exp, px, pb = load()
    pdates = [r[0] for r in pb]
    pvals = [r[1] for r in pb]

    def pct(d, window=60, min_obs=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - window + 1):i + 1] if v is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    puts = run_spread(etf, by_exp, px, "P")
    calls = run_spread(etf, by_exp, px, "C")
    print("认沽轮次 %d, 认购轮次 %d" % (len(puts), len(calls)))

    # 按月合并: PB<60 用认沽, 否则用认购
    pmap = {r["entry_date"]: r for r in puts}
    cmap = {r["entry_date"]: r for r in calls}
    entries = sorted(set(pmap) | set(cmap))
    merged = []
    for d in entries:
        p = pct(d) or 0.5
        if p < 0.6:
            if d in pmap:
                merged.append(pmap[d])
        else:
            if d in cmap:
                merged.append(cmap[d])

    res = {}
    for name, rs in (("put_only_gated", [r for r in puts if (pct(r["entry_date"]) or 0.5) < 0.6]),
                     ("switch", merged),
                     ("call_only", calls),
                     ("put_only_ungated", puts)):
        s = sim(rs)
        res[name] = {k: v for k, v in s.items() if k not in ("rows", "equity")}
        res[name]["rounds"] = len(rs)
        sides = {}
        for r in rs:
            sides[r["side"]] = sides.get(r["side"], 0) + 1
        res[name]["sides"] = sides
        print("%-18s 轮数%3d 期末%10.0f 年化%6.1f%% 回撤%5.1f%% (%9.0f) %s"
              % (name, len(rs), s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"], sides))
    json.dump({"summary": res,
               "switch_rows": sim(merged)["rows"],
               "switch_equity": sim(merged)["equity"],
               "gated_equity": sim([r for r in puts if (pct(r["entry_date"]) or 0.5) < 0.6])["equity"]},
              open(os.path.join(OUT, "switch.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
