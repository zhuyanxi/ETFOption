# -*- coding: utf-8 -*-
"""Backtest the final plan: 300k, 2.5 CNY/side, 30% margin cap, optional lot cap."""
import json

import backtest as bt
from capital_sim import simulate, fill_equity, stats, yearly

START, END = "2015-03-02", "2026-11-27"
INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
CAP = 0.30
LOT_CAPS = [None, 200, 100]


def main():
    cal = bt.load_db()[1]
    b = bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=FEE)
    rounds, _ = b.run()
    out = {}
    for mc in LOT_CAPS:
        rows, eq, final = simulate(rounds, initial=INITIAL, margin=MARGIN, frac=CAP, max_lots=mc)
        ev = fill_equity(eq, cal, initial=INITIAL)
        s = stats(rows, ev, final, initial=INITIAL)
        s["yearly"] = yearly(rows, ev, INITIAL)
        total_lots = sum(r["lots"] for r in rows)
        s["total_fee"] = round(total_lots * 10.0, 0)
        s["total_lots"] = total_lots
        key = "cap30" if mc is None else "cap30_lot%d" % mc
        out[key] = {"stats": s, "rows": rows, "equity": ev}
        print("%-12s final=%10.0f cagr=%5.1f%% dd=%5.1f%% (%9.0f) lots %.1f/%d fee=%9.0f"
              % (key, s["final"], s["cagr"] * 100, s["max_dd_pct"] * 100,
                 s["max_dd"], s["lots_avg"], s["lots_max"], s["total_fee"]))
    json.dump(out, open("../output/plan_final.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
