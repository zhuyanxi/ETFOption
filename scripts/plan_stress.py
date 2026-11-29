# -*- coding: utf-8 -*-
"""Stress test: commission 2.5 + slippage ~5 CNY/contract/side => fee 7.5."""
import json

import backtest as bt
from capital_sim import fill_equity, stats

START, END = "2015-03-02", "2026-11-27"
INITIAL, MARGIN, CAP, MAXLOTS = 300000.0, 1000.0, 0.30, 200


def sim(rounds, fee_mult):
    from capital_sim import simulate
    rows, eq, final = simulate(rounds, initial=INITIAL, margin=MARGIN, frac=CAP, max_lots=MAXLOTS)
    cal = bt.load_db()[1]
    ev = fill_equity(eq, cal, initial=INITIAL)
    s = stats(rows, ev, final, initial=INITIAL)
    s["total_fee"] = round(sum(r["lots"] for r in rows) * 4 * fee_mult, 0)
    return s, rows, ev


def main():
    out = {}
    for fee in (2.5, 7.5):
        rounds, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=fee).run()
        s, rows, ev = sim(rounds, fee)
        pnls = [r["pnl"] for r in rows]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        s["win_rate"] = len(wins) / len(pnls)
        s["avg_win"] = sum(wins) / len(wins)
        s["avg_loss"] = sum(losses) / len(losses)
        s["profit_loss_ratio"] = s["avg_win"] / abs(s["avg_loss"])
        out["fee%.1f" % fee] = {"stats": s, "rows": rows}
        print("fee=%.1f final=%10.0f cagr=%5.1f%% dd=%5.1f%% fee_sum=%9.0f win=%4.1f%% plr=%.2f"
              % (fee, s["final"], s["cagr"] * 100, s["max_dd_pct"] * 100, s["total_fee"],
                 s["win_rate"] * 100, s["profit_loss_ratio"]))
    json.dump(out, open("../output/plan_stress.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
