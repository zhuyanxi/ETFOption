# -*- coding: utf-8 -*-
"""高回撤容忍度(80%)的方案报告: 数据 + 渲染."""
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


def pb_fn():
    con = sqlite3.connect(DB)
    rows = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    dates = [r[0] for r in rows]; vals = [r[1] for r in rows]

    def f(d, window=60, min_obs=24):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        hist = [v for v in vals[max(0, i - window + 1):i + 1] if v is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)
    return f


def sim(rounds, frac, max_lots):
    cap = INITIAL
    eq, peak_lots, worst = [], 0, 0.0
    for r in rounds:
        lots = int(frac * cap // MARGIN)
        if max_lots:
            lots = min(lots, max_lots)
        if lots < 1:
            continue
        peak_lots = max(peak_lots, lots)
        if cap > 0:
            worst = min(worst, lots * r["pnl_yuan"] / cap)
        for d, cum in r["_daily"]:
            eq.append([d, cap + lots * cum])
        cap += lots * r["pnl_yuan"]
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    yrs = (dt.date.fromisoformat(rounds[-1]["exit_date"]) - dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
    return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "ddp": ddp, "dd": dd,
            "max_lots": peak_lots, "worst": worst, "years": yrs, "equity": eq}


def main():
    pb = pb_fn()
    gate = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    g = bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=FEE, gate=gate).run()[0]
    n = bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=FEE).run()[0]

    table = []
    for key, rounds in (("PB<60%", g), ("无闸门", n)):
        for frac, ml in ((0.30, 200), (0.40, 800), (0.50, 800), (0.50, 1200),
                         (0.60, 800), (0.60, 1200), (0.70, 1200)):
            s = sim(rounds, frac, ml)
            table.append({"strategy": key, "frac": frac, "cap": ml, "final": s["final"],
                          "cagr": s["cagr"], "ddp": s["ddp"], "dd": s["dd"],
                          "worst": s["worst"], "max_lots": s["max_lots"]})
            print("%-7s %3d%% cap%5d final=%10.0f cagr=%5.1f%% dd=%5.1f%% worst=%6.1f%%"
                  % (key, frac * 100, ml, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["worst"] * 100))

    rec = sim(g, 0.50, 1200)
    base = sim(g, 0.30, 200)
    payload = {"table": table, "rec": {k: v for k, v in rec.items() if k != "equity"},
               "rec_equity": rec["equity"], "base_equity": base["equity"],
               "base": {k: v for k, v in base.items() if k != "equity"}}
    json.dump(payload, open(os.path.join(OUT, "high_dd_report.json"), "w"), ensure_ascii=False, indent=1)
    print("rec 50%%/1200:", json.dumps(payload["rec"], ensure_ascii=False, default=str)[:220])


if __name__ == "__main__":
    main()
