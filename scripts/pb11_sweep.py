# -*- coding: utf-8 -*-
"""PB<1.1 闸门 + 高仓位(50%~90%), 无手数上限."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
START, END = "2015-03-02", "2026-11-27"
TOTAL_YEARS = 11.74
FRACS = [0.50, 0.60, 0.70, 0.80, 0.90]


def main():
    con = sqlite3.connect(DB)
    pb = [(r[0], r[1]) for r in
          con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    dates = [r[0] for r in pb]; vals = [r[1] for r in pb]

    def pb_at(d):
        i = bisect.bisect_right(dates, d) - 1
        return vals[i] if i >= 0 else None

    gate = lambda d: (pb_at(d) if pb_at(d) is not None else 9) < 1.1
    rounds, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6,
                            min_credit_ratio=0.30, fee=FEE, gate=gate).run()
    print("PB<1.1 放行的轮次:", [(r["entry_date"], r["exit_date"], r["pnl_yuan"]) for r in rounds])
    print()

    out = {}
    for frac in FRACS:
        cap = INITIAL
        eq, rows = [], []
        for r in rounds:
            lots = int(frac * cap // MARGIN)
            if lots < 1:
                continue
            for d, cum in r["_daily"]:
                eq.append([d, cap + lots * cum])
            pnl = lots * r["pnl_yuan"]
            rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": lots,
                         "pnl": round(pnl, 2), "cap": round(cap + pnl, 2),
                         "ret": round(pnl / cap, 4)})
            cap += pnl
        # 空仓期资金曲线走平: 用完整日历补齐
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        out["%d" % int(frac * 100)] = {
            "frac": frac, "final": cap, "cagr": (cap / INITIAL) ** (1 / TOTAL_YEARS) - 1,
            "dd": dd, "ddp": ddp, "rows": rows,
            "max_lots": max((x["lots"] for x in rows), default=0),
            "worst": min((x["pnl"] for x in rows), default=0),
            "equity": eq,
        }
        print("仓位 %2d%%: 期末 %10.0f 年化 %5.1f%% 回撤 %5.1f%% (%9.0f) 最大手数 %d 最差单轮 %9.0f" %
              (frac * 100, cap, out["%d" % int(frac * 100)]["cagr"] * 100, ddp * 100, dd,
               out["%d" % int(frac * 100)]["max_lots"], out["%d" % int(frac * 100)]["worst"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "pb11_sweep.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "pb11_sweep_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
