# -*- coding: utf-8 -*-
"""高回撤容忍度(80%)下的仓位/策略组合扫描."""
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


def pb_pct_fn():
    con = sqlite3.connect(DB)
    rows = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    dates = [r[0] for r in rows]
    vals = [r[1] for r in rows]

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
    eq = []
    for r in rounds:
        lots = int(frac * cap // MARGIN)
        if max_lots:
            lots = min(lots, max_lots)
        if lots < 1:
            continue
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
    return cap, dd, ddp, (cap / INITIAL) ** (1 / yrs) - 1 if cap > 0 else -1, yrs


def main():
    pb = pb_pct_fn()
    gate60 = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    res = {}
    runs = {}
    for key, kw in (("v2", dict(rule="to-expiry", exit_before=6)),
                    ("v2p", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30)),
                    ("v2_pb60", dict(rule="to-expiry", exit_before=6, gate=gate60))):
        runs[key] = bt.Backtest(START, END, fee=FEE, **kw).run()[0]
    print("%-10s %5s %6s %10s %7s %7s" % ("策略", "仓位", "手数上限", "期末", "年化", "回撤%"))
    for key, rounds in runs.items():
        for frac in (0.40, 0.50, 0.60, 0.70):
            for ml in (400, 0):
                cap, dd, ddp, cagr, yrs = sim(rounds, frac, ml)
                tag = "%s_%d_%s" % (key, int(frac * 100), ml or "none")
                res[tag] = {"final": cap, "cagr": cagr, "dd": dd, "ddp": ddp, "years": yrs,
                            "rounds": len(rounds)}
                print("%-10s %4d%% %6s %10.0f %6.1f%% %6.1f%%" %
                      (key, frac * 100, ml or "无", cap, cagr * 100, ddp * 100))
    json.dump(res, open(os.path.join(OUT, "high_dd_sweep.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
