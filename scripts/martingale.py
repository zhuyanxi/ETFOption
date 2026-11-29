# -*- coding: utf-8 -*-
"""Martingale bull-put-spread - parameterised runner.

Variants
--------
* mult=2.0, roll=True  : 用户策略（跌破买腿行权价 -> 平仓、翻倍重开）
* mult=1.0, roll=True  : 跌破后按原组数重开（不翻倍）
* roll=False           : 跌破也不动，持有到期
"""
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")

INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
ENTRY_FRAC, CAP_FRAC = 0.05, 0.50


def load():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    px = {}
    for sid, d, c in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
        px[(sid, d)] = c
    con.close()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    return etf, by_exp, px


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def unit_on(c, d):
    if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
        return 10000.0
    return 10000.0 if d < c["adjust_date"] else 10000.0 * (c["strike"] / c["strike_after_adjust"])


def pick_legs(by_exp, exp, d, S, width=0.1):
    cands = []
    for c in by_exp.get(exp, []):
        if c["side"] != "P" or c["list_date"] > d or c["expiry_date"] < d:
            continue
        cands.append((c, strike_on(c, d)))
    if len(cands) < 2:
        return None
    c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
    lowers = [x for x in cands if x[1] < k1 - 1e-9]
    if not lowers:
        return None
    c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - width)))
    return c1, c2, k1, k2


def run(etf, by_exp, px, mult=2.0, roll=True, entry_frac=ENTRY_FRAC, cap_frac=CAP_FRAC,
        initial=INITIAL):
    cal = sorted(etf)
    expiries = sorted(by_exp)
    entry = next(d for d in cal if d >= "2015-03-02")
    cap = initial
    trades, months, equity = [], [], []
    peak, max_dd = initial, 0.0

    while entry <= cal[-1]:
        exps = [e for e in expiries if e > entry]
        if not exps:
            break
        exp = exps[0]
        S = etf[entry]
        lots = int(entry_frac * cap // MARGIN)
        if lots < 1:
            months.append({"entry": entry, "exit": exp, "skipped": True, "rolls": 0, "pnl": 0.0,
                           "cap_start": round(cap, 2), "cap_end": round(cap, 2),
                           "lots_final": 0, "ret": 0.0})
            entry = exp
            if entry not in etf:
                break
            continue
        picked = pick_legs(by_exp, exp, entry, S)
        if not picked:
            entry = exp
            if entry not in etf:
                break
            continue
        c1, c2, K1, K2 = picked
        p1, p2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
        if p1 is None or p2 is None:
            entry = exp
            if entry not in etf:
                break
            continue

        cap_start = cap
        credit = (p1 * unit_on(c1, entry) - p2 * unit_on(c2, entry)) * lots
        cap -= FEE * 2 * lots
        month_pnl = -FEE * 2 * lots
        trades.append({"entry": entry, "date": entry, "expiry": exp, "K1": K1, "K2": K2,
                       "lots": lots, "kind": "open", "credit": round(credit, 2), "cost": 0.0,
                       "fee": round(FEE * 2 * lots, 2), "pnl": round(-FEE * 2 * lots, 2),
                       "cap_after": round(cap, 2), "rolls": 0, "S": S})

        i0, i1 = cal.index(entry), (cal.index(exp) if exp in etf else len(cal) - 1)
        rolls = 0
        for i in range(i0 + 1, i1 + 1):
            d = cal[i]
            S_t = etf[d]
            u1, u2 = unit_on(c1, d), unit_on(c2, d)

            if d == exp:
                settle = (max(0.0, K1 - S_t) * u1 - max(0.0, K2 - S_t) * u2) * lots
                fee = FEE * 2 * lots
                pnl = credit - settle - fee
                cap += pnl
                month_pnl += pnl
                trades.append({"entry": entry, "date": d, "expiry": exp, "K1": K1, "K2": K2,
                               "lots": lots, "kind": "settle", "credit": round(credit, 2),
                               "cost": round(settle, 2), "fee": round(fee, 2), "pnl": round(pnl, 2),
                               "cap_after": round(cap, 2), "rolls": rolls, "S": S_t})
                equity.append([d, round(cap, 2)])
                break

            q1, q2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
            if q1 is not None and q2 is not None:
                mark = (q1 * u1 - q2 * u2) * lots
                eq = cap + (credit - mark)
                equity.append([d, round(eq, 2)])
                peak = max(peak, eq)
                max_dd = max(max_dd, peak - eq)

            if not roll:
                continue
            if S_t < K2 - 1e-9:
                q1, q2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
                if q1 is None or q2 is None:
                    continue
                cost = (q1 * u1 - q2 * u2) * lots
                fee = FEE * 2 * lots
                pnl = credit - cost - fee
                cap += pnl
                month_pnl += pnl
                trades.append({"entry": entry, "date": d, "expiry": exp, "K1": K1, "K2": K2,
                               "lots": lots, "kind": "roll_close", "credit": round(credit, 2),
                               "cost": round(cost, 2), "fee": round(fee, 2), "pnl": round(pnl, 2),
                               "cap_after": round(cap, 2), "rolls": rolls, "S": S_t})
                picked = pick_legs(by_exp, exp, d, S_t)
                if not picked:
                    break
                n1, n2, nK1, nK2 = picked
                np1, np2 = px.get((n1["security_id"], d)), px.get((n2["security_id"], d))
                if np1 is None or np2 is None:
                    break
                new_lots = min(int(mult * lots), int(cap_frac * cap // MARGIN))
                if new_lots < 1:
                    break
                c1, c2, K1, K2 = n1, n2, nK1, nK2
                lots = new_lots
                credit = (np1 * unit_on(c1, d) - np2 * unit_on(c2, d)) * lots
                cap -= FEE * 2 * lots
                month_pnl -= FEE * 2 * lots
                rolls += 1
                trades.append({"entry": entry, "date": d, "expiry": exp, "K1": K1, "K2": K2,
                               "lots": lots, "kind": "roll_open", "credit": round(credit, 2),
                               "cost": 0.0, "fee": round(FEE * 2 * lots, 2),
                               "pnl": round(-FEE * 2 * lots, 2), "cap_after": round(cap, 2),
                               "rolls": rolls, "S": S_t})

        months.append({"entry": entry, "exit": exp, "skipped": False, "rolls": rolls,
                       "pnl": round(month_pnl, 2), "cap_start": round(cap_start, 2),
                       "cap_end": round(cap, 2), "lots_final": lots,
                       "ret": round(month_pnl / cap_start, 6)})
        entry = exp
        if entry not in etf:
            break

    peak2 = initial
    for _, v in equity:
        peak2 = max(peak2, v)
        max_dd = max(max_dd, peak2 - v)
    return {"trades": trades, "months": months, "equity": equity, "final": cap,
            "initial": initial, "max_dd": round(max_dd, 2)}


def main():
    etf, by_exp, px = load()
    out = {}
    for key, kw in (("martingale", dict(mult=2.0)),
                    ("no_double", dict(mult=1.0)),
                    ("no_roll", dict(roll=False))):
        res = run(etf, by_exp, px, **kw)
        out[key] = res
        ms = [m for m in res["months"] if not m["skipped"]]
        rolled = [m for m in ms if m["rolls"] > 0]
        print("%-11s final=%9.0f 总收益=%7.1f%% 最大回撤=%8.0f (%4.1f%%) 月数=%d 移仓月=%d 最大单月亏损=%9.0f"
              % (key, res["final"], (res["final"] / res["initial"] - 1) * 100, res["max_dd"],
                 res["max_dd"] / max(res["equity"], key=lambda x: x[1])[1] * 100 * 0 + res["max_dd"] / 300000 * 100,
                 len(ms), len(rolled), min(m["pnl"] for m in ms)))
    json.dump(out, open(os.path.join(OUT, "martingale.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
