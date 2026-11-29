# -*- coding: utf-8 -*-
"""PB 绝对阈值闸门 vs 分位闸门."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC = 300000.0, 1000.0, 2.5, 0.50
START, END = "2015-03-02", "2026-11-27"


def load_pb():
    con = sqlite3.connect(DB)
    rows = [(r[0], r[1]) for r in
            con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    return rows


def make_gates(pb):
    dates = [r[0] for r in pb]
    vals = [r[1] for r in pb]

    def abs_pb(d):
        i = bisect.bisect_right(dates, d) - 1
        return vals[i] if i >= 0 else None

    def pct(d, window=60, min_obs=24):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        hist = [v for v in vals[max(0, i - window + 1):i + 1] if v is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)

    return abs_pb, pct


def sim(rounds, frac=FRAC, max_lots=None):
    cap = INITIAL
    eq, rows = [], []
    for r in rounds:
        lots = int(frac * cap // MARGIN)
        if max_lots:
            lots = min(lots, max_lots)
        if lots < 1:
            continue
        for d, cum in r["_daily"]:
            eq.append([d, cap + lots * cum])
        pnl = lots * r["pnl_yuan"]
        rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": lots,
                     "pnl": round(pnl, 2), "cap": round(cap + pnl, 2),
                     "K1": r["atm_strike"], "S": r["underlying"]})
        cap += pnl
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    yrs = ((dt.date.fromisoformat(rounds[-1]["exit_date"]) -
            dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25)
    return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
            "rounds": len(rounds), "years": yrs, "equity": eq, "rows": rows,
            "first": rounds[0]["entry_date"], "last": rounds[-1]["entry_date"]}


def main():
    pb = load_pb()
    abs_pb, pct = make_gates(pb)
    variants = [
        ("分位<60%（基准）", lambda d: (pct(d) if pct(d) is not None else 0.5) < 0.6),
        ("PB<1.1", lambda d: (abs_pb(d) if abs_pb(d) is not None else 9) < 1.1),
        ("PB<1.2", lambda d: (abs_pb(d) if abs_pb(d) is not None else 9) < 1.2),
        ("PB<1.3", lambda d: (abs_pb(d) if abs_pb(d) is not None else 9) < 1.3),
        ("PB<1.4", lambda d: (abs_pb(d) if abs_pb(d) is not None else 9) < 1.4),
    ]
    out = {}
    for name, gate in variants:
        rounds, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6,
                                min_credit_ratio=0.30, fee=FEE, gate=gate).run()
        s = sim(rounds)
        s["detail"] = [{k: v for k, v in r.items() if k != "daily"} for r in rounds]
        out[name] = s
        print("%-16s 轮数%3d 期末%11.0f 年化%6.1f%% 回撤%5.1f%% 首单%s 末单%s" %
              (name, len(rounds), s["final"], s["cagr"] * 100, s["ddp"] * 100,
               rounds[0]["entry_date"], rounds[-1]["entry_date"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "pb_abs_gate.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "pb_abs_gate_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
