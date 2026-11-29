# -*- coding: utf-8 -*-
"""80% 回撤容忍度方案：数据（V2+ 权利金过滤 + PB<60% 闸门）。"""
import json
import os

import backtest as bt
import high_dd_report as H

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def main():
    pb = H.pb_fn()
    gate = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    g = bt.Backtest(H.START, H.END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30,
                    fee=2.5, gate=gate).run()[0]
    table = []
    for frac in (0.30, 0.40, 0.50, 0.60, 0.70):
        for ml in (200, 400, 800, 1200):
            s = H.sim(g, frac, ml)
            table.append({"frac": frac, "cap": ml, "final": s["final"], "cagr": s["cagr"],
                          "ddp": s["ddp"], "dd": s["dd"], "worst": s["worst"],
                          "max_lots": s["max_lots"]})
    rec = H.sim(g, 0.50, 1200)
    mid = H.sim(g, 0.40, 1200)
    base = H.sim(g, 0.30, 200)
    payload = {"table": table,
               "rec": {k: v for k, v in rec.items() if k != "equity"},
               "rec_eq": rec["equity"],
               "mid": {k: v for k, v in mid.items() if k != "equity"},
               "mid_eq": mid["equity"],
               "base": {k: v for k, v in base.items() if k != "equity"},
               "base_eq": base["equity"]}
    json.dump(payload, open(os.path.join(OUT, "dd80.json"), "w"), ensure_ascii=False, indent=1)
    for k in ("base", "mid", "rec"):
        s = payload[k]
        print("%-4s final=%10.0f cagr=%5.1f%% dd=%5.1f%% (%9.0f) worst=%6.1f%% lots=%d" %
              (k, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"], s["worst"] * 100, s["max_lots"]))


if __name__ == "__main__":
    main()
