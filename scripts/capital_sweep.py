# -*- coding: utf-8 -*-
"""Sweep the margin-utilisation cap (10%~50%) for the compounding strategy."""
import json
import os

import backtest as bt
from capital_sim import simulate, fill_equity, stats, yearly

START, END = "2015-03-02", "2026-11-27"
MARGIN = 1000.0
CAPS = [0.10, 0.20, 0.30, 0.40, 0.50]
INITIALS = [3000.0, 30000.0]

STRATS = {
    "v2": dict(rule="to-expiry", exit_before=6),
    "v2p": dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30),
}


def main():
    cal = bt.load_db()[1]
    rounds = {}
    for key, kw in STRATS.items():
        b = bt.Backtest(START, END, **kw)
        rounds[key], _ = b.run()

    payload = {"caps": CAPS, "initials": INITIALS, "margin": MARGIN,
               "start": START, "end": END, "runs": {}}

    for init in INITIALS:
        for cap in CAPS:
            for key in ("v2", "v2p"):
                rows, eq, final = simulate(rounds[key], initial=init, margin=MARGIN, frac=cap)
                ev = fill_equity(eq, cal, initial=init)
                s = stats(rows, ev, final, initial=init)
                s["cap"] = cap
                s["initial"] = init
                s["yearly"] = yearly(rows, ev, init)
                tag = "%s_%d_%02d" % (key, int(init), int(cap * 100))
                payload["runs"][tag] = {"stats": s, "rows": rows, "equity": ev}
                print("%-18s init=%6d cap=%3d%% final=%9.0f cagr=%5.1f%% dd=%5.1f%% (%7.0f) lots %.1f/%d traded=%d"
                      % (key, init, cap * 100, s["final"], s["cagr"] * 100,
                         s["max_dd_pct"] * 100, s["max_dd"], s["lots_avg"], s["lots_max"], s["traded"]))

    with open(os.path.join("..", "output", "capital_sweep.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
