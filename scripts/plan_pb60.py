# -*- coding: utf-8 -*-
"""新版执行计划：V2+ 价差 + PB<60% 估值闸门。生成数据并渲染报告。"""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")

INITIAL, MARGIN, FEE, FRAC, MAX_LOTS = 300000.0, 1000.0, 2.5, 0.50, None
START, END = "2015-03-02", "2026-11-27"


def pb_data():
    con = sqlite3.connect(DB)
    rows = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    return rows


def main():
    pb = pb_data()
    pdates = [r[0] for r in pb]
    pvals = [r[1] for r in pb]

    def pb_pct(d, window=60, min_obs=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - window + 1):i + 1] if v is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    gate = lambda d: (pb_pct(d) if pb_pct(d) is not None else 0.5) < 0.6

    b = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30,
                    fee=FEE, gate=gate)
    rounds, _ = b.run()

    cap = INITIAL
    rows, equity = [], []
    for r in rounds:
        lots = int(FRAC * cap // MARGIN)
        if MAX_LOTS:
            lots = min(lots, MAX_LOTS)
        if lots < 1:
            continue
        for d, cum in r["_daily"]:
            equity.append([d, round(cap + lots * cum, 2)])
        pnl = lots * r["pnl_yuan"]
        rows.append({
            "entry": r["entry_date"], "exit": r["exit_date"],
            "K1": r["atm_strike"], "K2": r["long_strike"], "lots": lots,
            "margin": lots * MARGIN, "cap_before": round(cap, 2),
            "credit": round(lots * r["credit_yuan"], 2),
            "pnl": round(pnl, 2), "cap_after": round(cap + pnl, 2),
            "ret": round(pnl / cap, 5), "pb_pct": round((pb_pct(r["entry_date"]) or 0) * 100, 1),
            "S": r["underlying"], "S_exit": r["underlying_exit"],
            "dev": r.get("trade_dev"),
        })
        cap += pnl
    equity.append([rows[-1]["exit"], round(cap, 2)])

    # 统计
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in equity:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    years = (dt.date.fromisoformat(rows[-1]["exit"]) - dt.date.fromisoformat(rows[0]["entry"])).days / 365.25
    cagr = (cap / INITIAL) ** (1 / years) - 1

    # 逐年
    yearly = {}
    for r in rows:
        yearly.setdefault(r["entry"][:4], []).append(r)
    year_rows = []
    last_cap = INITIAL
    for y in range(int(rows[0]["entry"][:4]), int(rows[-1]["entry"][:4]) + 1):
        rs = yearly.get(str(y), [])
        if rs:
            last_cap = rs[-1]["cap_after"]
            year_rows.append({"year": str(y), "rounds": len(rs),
                              "pnl": round(sum(x["pnl"] for x in rs), 2),
                              "lots_avg": round(sum(x["lots"] for x in rs) / len(rs), 1),
                              "lots_max": max(x["lots"] for x in rs),
                              "cap_end": last_cap})
        else:
            year_rows.append({"year": str(y), "rounds": 0, "pnl": 0.0,
                              "lots_avg": 0.0, "lots_max": 0, "cap_end": last_cap})

    # 当前状态
    last_pct = pb_pct("2026-11-27")
    hist = [v for v in pvals[-60:] if v is not None]
    # PB 分位曲线(月末)
    pb_curve = []
    for d in pdates:
        if d < "2015-02-01":
            continue
        p = pb_pct(d)
        if p is not None:
            pb_curve.append([d, round(p, 4), round(pvals[pdates.index(d)], 3)])

    payload = {
        "initial": INITIAL, "final": round(cap, 2), "years": round(years, 2),
        "pb_curve": pb_curve,
        "cagr": cagr, "dd": round(dd, 2), "ddp": ddp,
        "rounds": rows, "equity": equity, "labels": [p[0] for p in equity],
        "yearly": year_rows,
        "win": sum(1 for r in rows if r["pnl"] > 0) / len(rows),
        "avg_pnl": sum(r["pnl"] for r in rows) / len(rows),
        "avg_lots": sum(r["lots"] for r in rows) / len(rows),
        "max_lots": max(r["lots"] for r in rows),
        "worst": min(rows, key=lambda r: r["pnl"]),
        "best": max(rows, key=lambda r: r["pnl"]),
        "current": {
            "pb": pvals[-1], "date": pdates[-1], "pct": round(last_pct * 100, 1),
            "thr": round(sorted(hist)[int(len(hist) * 0.6)], 2),
            "min": round(min(hist), 2), "median": round(sorted(hist)[len(hist) // 2], 2),
            "max": round(max(hist), 2),
            "next": "2026-12-23", "lots_now": int(FRAC * INITIAL // MARGIN),
        },
    }
    json.dump(payload, open(os.path.join(OUT, "plan_pb60.json"), "w"), ensure_ascii=False, indent=1)
    print("rounds", len(rows), "final", round(cap), "cagr %.1f%%" % (cagr * 100),
          "dd %.1f%%" % (ddp * 100), "当前 PB %.2f 分位 %.1f%% 门槛 %.2f" %
          (pvals[-1], last_pct * 100, sorted(hist)[int(len(hist) * 0.6)]))


if __name__ == "__main__":
    main()
