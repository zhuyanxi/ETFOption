# -*- coding: utf-8 -*-
"""生成报告数据: 基线 / PB<60 / PB<50 / PE<50 的资金曲线与统计."""
import json
import os

import backtest as bt
from optimize_final import run, pct_or
from optimize_v2p import END, START, make_pct, load_series
from optimize_v2p2 import sim_dynamic
from optimize_v2p import INITIAL, FRAC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")


def equity_of(rounds):
    cap = INITIAL
    eq = []
    for r in rounds:
        lots = min(int(FRAC * cap // 1000), 200)
        if lots < 1:
            continue
        for d, cum in r["_daily"]:
            eq.append([d, round(cap + lots * cum, 2)])
        cap += lots * r["pnl_yuan"]
    return eq, cap


def main():
    pe, iv = load_series()
    pe_pct = make_pct(pe, 1, 60, 24)
    pb_pct = make_pct(pe, 2, 60, 24)

    variants = [
        ("基线 V2+", None),
        ("PB 分位 < 60%", lambda d: pct_or(pb_pct(d)) < 0.6),
        ("PB 分位 < 50%", lambda d: pct_or(pb_pct(d)) < 0.5),
        ("PE 分位 < 50%", lambda d: pct_or(pe_pct(d)) < 0.5),
        ("PE 分位 < 40%", lambda d: pct_or(pe_pct(d)) < 0.4),
    ]
    payload = {"variants": {}, "labels": None}
    for name, gate in variants:
        b = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30,
                        fee=2.5, gate=gate)
        rounds, _ = b.run()
        eq, cap = equity_of(rounds)
        per = [r["pnl_yuan"] for r in rounds]
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        oos, _ = run(gate, start="2022-01-01")
        yearly = {}
        for r in rounds:
            y = r["entry_date"][:4]
            yearly[y] = yearly.get(y, 0) + 1
        payload["variants"][name] = {
            "rounds": len(rounds), "sum": sum(per), "avg": sum(per) / len(per),
            "win": sum(1 for p in per if p > 0) / len(per),
            "final": cap, "dd": round(dd), "ddp": ddp, "equity": eq,
            "first": rounds[0]["entry_date"], "last": rounds[-1]["entry_date"],
            "oos": oos, "yearly": yearly,
        }
        print("%-14s rounds=%3d final=%9.0f dd=%5.1f%% avg=%5.0f last=%s" %
              (name, len(rounds), cap, ddp * 100, sum(per) / len(per), rounds[-1]["entry_date"]))
    payload["labels"] = [p[0] for p in payload["variants"]["基线 V2+"]["equity"]]
    json.dump(payload, open(os.path.join(OUT, "v2p_report.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
