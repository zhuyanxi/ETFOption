# -*- coding: utf-8 -*-
"""Compare: V2 vs V2+ under a 200-lot cap, and a drawdown brake overlay."""
import json

import backtest as bt
from capital_sim import fill_equity, stats, yearly

START, END = "2015-03-02", "2026-11-27"
INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
CAP = 0.30


def simulate(rounds, initial=INITIAL, margin=MARGIN, frac=CAP, max_lots=200,
             brake_at=None, brake_mult=0.5, restore_at=0.10):
    cap = initial
    peak = initial
    rows, equity = [], []
    for r in rounds:
        dd = 1 - cap / peak if peak else 0
        eff = frac * brake_mult if (brake_at and dd >= brake_at) else frac
        lots = int((eff * cap) // margin)
        if max_lots is not None:
            lots = min(lots, max_lots)
        if lots < 1:
            rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": 0,
                         "cap_before": round(cap, 2), "margin": 0, "pnl": 0.0,
                         "cap_after": round(cap, 2), "ret": 0.0, "skipped": True})
            continue
        for d, cum in r["_daily"]:
            v = cap + lots * cum
            equity.append([d, round(v, 2)])
            peak = max(peak, v)
        cap_after = cap + lots * r["pnl_yuan"]
        rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": lots,
                     "cap_before": round(cap, 2), "margin": round(lots * margin, 2),
                     "pnl": round(lots * r["pnl_yuan"], 2),
                     "cap_after": round(cap_after, 2),
                     "ret": round(lots * r["pnl_yuan"] / cap, 6), "skipped": False})
        cap = cap_after
    return rows, equity, cap


def main():
    cal = bt.load_db()[1]
    out = {}
    for key, kw in (("v2", dict(rule="to-expiry", exit_before=6, fee=FEE)),
                    ("v2p", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE))):
        rounds, _ = bt.Backtest(START, END, **kw).run()
        for name, opts in (("lot200", dict(max_lots=200)),
                           ("lot200_brake30", dict(max_lots=200, brake_at=0.30))):
            rows, eq, final = simulate(rounds, **opts)
            ev = fill_equity(eq, cal, initial=INITIAL)
            s = stats(rows, ev, final, initial=INITIAL)
            s["yearly"] = yearly(rows, ev, INITIAL)
            s["total_fee"] = round(sum(r["lots"] for r in rows) * 10.0, 0)
            out["%s_%s" % (key, name)] = {"stats": s, "rows": rows, "equity": ev}
            print("%-4s %-16s final=%10.0f cagr=%5.1f%% dd=%5.1f%% (%9.0f) lots %.0f/%d fee=%8.0f"
                  % (key, name, s["final"], s["cagr"] * 100, s["max_dd_pct"] * 100,
                     s["max_dd"], s["lots_avg"], s["lots_max"], s["total_fee"]))
    json.dump(out, open("../output/plan_compare.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
