# -*- coding: utf-8 -*-
"""高回撤容忍度下的细化扫描: 手数上限 x 仓位."""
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
    """返回 期末, 年化, 最大回撤%, 最大手数, 最差单轮占当时资金%"""
    cap = INITIAL
    eq = []
    peak_lots = 0
    worst_pct = 0.0
    for r in rounds:
        lots = int(frac * cap // MARGIN)
        if max_lots:
            lots = min(lots, max_lots)
        if lots < 1:
            continue
        peak_lots = max(peak_lots, lots)
        if cap > 0:
            worst_pct = min(worst_pct, lots * r["pnl_yuan"] / cap)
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
    return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "ddp": ddp,
            "max_lots": peak_lots, "worst": worst_pct, "years": yrs}


def main():
    pb = pb_fn()
    gate = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    rounds = {
        "v2": bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=FEE).run()[0],
        "v2_pb60": bt.Backtest(START, END, rule="to-expiry", exit_before=6, fee=FEE, gate=gate).run()[0],
    }
    res = {}
    print("%-9s %5s %5s %10s %7s %7s %6s %8s" % ("策略", "仓位", "上限", "期末", "年化", "回撤%", "最大手", "最差单轮%"))
    for key, r in rounds.items():
        for frac in (0.50, 0.60, 0.70):
            for ml in (200, 400, 800, 1200):
                s = sim(r, frac, ml)
                res["%s_%d_%d" % (key, frac * 100, ml)] = s
                print("%-9s %4d%% %5d %10.0f %6.1f%% %6.1f%% %6d %7.1f%%" %
                      (key, frac * 100, ml, s["final"], s["cagr"] * 100, s["ddp"] * 100,
                       s["max_lots"], s["worst"] * 100))
    json.dump(res, open(os.path.join(OUT, "high_dd2.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
