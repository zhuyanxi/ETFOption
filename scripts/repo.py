# -*- coding: utf-8 -*-
"""dd80 + 国债逆回购: 空仓月/闲置资金按年化 r 计息."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC, MAX_LOTS = 300000.0, 1000.0, 2.5, 0.50, 1200
START, END = "2015-03-02", "2026-11-27"


def pb_fn():
    con = sqlite3.connect(DB)
    rows = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    dates = [r[0] for r in rows]; vals = [r[1] for r in rows]

    def f(d, w=60, mo=24):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        hist = [v for v in vals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)
    return f


def run(rate, mode="idle_only"):
    """mode: idle_only = 只在空仓期计息; all_cash = 持仓期闲置资金也计息."""
    pb = pb_fn()
    gate = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    rounds, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6,
                            min_credit_ratio=0.30, fee=FEE, gate=gate).run()
    cap = INITIAL
    equity = []
    prev_d = None
    interest_total = 0.0
    for r in rounds:
        entry, exit_ = r["entry_date"], r["exit_date"]
        if prev_d is not None:                      # 空仓期
            days = (dt.date.fromisoformat(entry) - dt.date.fromisoformat(prev_d)).days
            gain = cap * rate * days / 365.0
            cap += gain
            interest_total += gain
        lots = min(int(FRAC * cap // MARGIN), MAX_LOTS)
        if lots < 1:
            prev_d = exit_
            continue
        margin = lots * MARGIN
        last = entry
        for d, cum in r["_daily"]:
            if mode == "all_cash" and rate > 0:
                days = (dt.date.fromisoformat(d) - dt.date.fromisoformat(last)).days
                free = max(0.0, cap - margin)
                gain = free * rate * days / 365.0
                cap += gain
                interest_total += gain
            last = d
            equity.append([d, cap + lots * cum])
        cap += lots * r["pnl_yuan"]
        prev_d = exit_
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in equity:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    yrs = (dt.date.fromisoformat(rounds[-1]["exit_date"]) - dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
    return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
            "interest": interest_total, "rounds": len(rounds), "years": yrs, "equity": equity}


def main():
    out = {}
    print("%-22s %10s %7s %7s %10s" % ("方案", "期末", "年化", "回撤%", "逆回购利息"))
    for label, rate, mode in (
            ("基准(不计息)", 0.0, "idle_only"),
            ("空仓期 1.5%", 0.015, "idle_only"),
            ("空仓期 2.0%", 0.020, "idle_only"),
            ("空仓期 2.5%", 0.025, "idle_only"),
            ("全部闲资 1.5%", 0.015, "all_cash"),
            ("全部闲资 2.0%", 0.020, "all_cash"),
            ("全部闲资 2.5%", 0.025, "all_cash")):
        s = run(rate, mode)
        out[label] = s
        print("%-22s %10.0f %6.1f%% %6.1f%% %10.0f" %
              (label, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["interest"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "repo.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "repo_equity.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
