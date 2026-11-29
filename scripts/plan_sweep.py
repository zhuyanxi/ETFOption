# -*- coding: utf-8 -*-
"""300k capital, 2.5 CNY/side fees: pick a margin cap that keeps max DD under 50%."""
import json
import os

import backtest as bt
from capital_sim import simulate, fill_equity, stats

START, END = "2015-03-02", "2026-11-27"
INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5


def main():
    cal = bt.load_db()[1]
    out = {}
    for key, kw in (("v2", dict(rule="to-expiry", exit_before=6, fee=FEE)),
                    ("v2p", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE))):
        b = bt.Backtest(START, END, **kw)
        rounds, _ = b.run()
        gross = sum(r["gross_pnl_yuan"] for r in rounds)
        fees_per_lot = sum(r["fee_yuan"] for r in rounds) / len(rounds)
        for cap in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
            rows, eq, final = simulate(rounds, initial=INITIAL, margin=MARGIN, frac=cap)
            ev = fill_equity(eq, cal, initial=INITIAL)
            s = stats(rows, ev, final, initial=INITIAL)
            fees = sum(r["pnl"] * 0 + 0 for r in rows)  # placeholder
            total_lots = sum(r["lots"] for r in rows)
            fee_total = total_lots * fees_per_lot
            out["%s_%02d" % (key, int(cap * 100))] = {
                "cap": cap, "final": s["final"], "cagr": s["cagr"], "dd_pct": s["max_dd_pct"],
                "dd": s["max_dd"], "lots_avg": s["lots_avg"], "lots_max": s["lots_max"],
                "total_fee": round(fee_total, 0), "traded": s["traded"],
                "total_lots": total_lots,
            }
            print("%-4s cap=%2d%% final=%10.0f cagr=%5.1f%% dd=%5.1f%% (%9.0f) lots %.1f/%d fee=%9.0f"
                  % (key, cap * 100, s["final"], s["cagr"] * 100, s["max_dd_pct"] * 100,
                     s["max_dd"], s["lots_avg"], s["lots_max"], fee_total))
        print()
    json.dump(out, open("../output/plan_sweep_300k.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
