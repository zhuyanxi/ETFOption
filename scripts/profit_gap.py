# -*- coding: utf-8 -*-
"""plan_pb60 每轮的「盈利价差额」:(ATM开 - ATM-0.1开) - (ATM平 - ATM-0.1平)."""
import bisect
import datetime as dt
import json
import os
import sqlite3
import statistics as st

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
START, END = "2015-03-02", "2026-11-27"


def main():
    con = sqlite3.connect(DB)
    pb = [(r[0], r[1]) for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    dates = [r[0] for r in pb]; vals = [r[1] for r in pb]

    def pct(d, w=60, mo=24):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        hist = [v for v in vals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)

    gate = lambda d: (pct(d) if pct(d) is not None else 0.5) < 0.6
    rounds, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6,
                            min_credit_ratio=0.30, fee=2.5, gate=gate).run()

    rows = []
    for i, r in enumerate(rounds, 1):
        es, el = r["entry_short"], r["entry_long"]
        xs, xl = r["exit_short"], r["exit_long"]
        gap = (es - el) - (xs - xl)
        rows.append({
            "轮次": i, "开仓日": r["entry_date"], "平仓日": r["exit_date"],
            "ATM开仓": round(es, 4), "ATM-0.1开仓": round(el, 4),
            "ATM平仓": round(xs, 4), "ATM-0.1平仓": round(xl, 4),
            "盈利价差额": round(gap, 4),
            "行权价": round(r["atm_strike"], 3), "低腿行权价": round(r["long_strike"], 3),
            "单组盈亏元": round(r["pnl_yuan"], 2),
            "单位_开": int(r["unit_short_in"]), "单位_平": int(r["unit_short_out"]),
            "调整": int(bool(r["short_adj"] or r["long_adj"])),
            "PB分位": round((pct(r["entry_date"]) or 0) * 100, 1),
        })

    gaps = [x["盈利价差额"] for x in rows]
    s = sorted(gaps)

    def q(p):
        return s[min(len(s) - 1, int(p * len(s)))]

    stats = {
        "n": len(gaps), "mean": st.mean(gaps), "median": st.median(gaps), "std": st.stdev(gaps),
        "min": min(gaps), "max": max(gaps),
        "p10": q(0.10), "p25": q(0.25), "p75": q(0.75), "p90": q(0.90),
        "win": sum(1 for g in gaps if g > 0) / len(gaps),
        "sum": sum(gaps),
        "avg_win": st.mean([g for g in gaps if g > 0]) if any(g > 0 for g in gaps) else 0,
        "avg_loss": st.mean([g for g in gaps if g <= 0]) if any(g <= 0 for g in gaps) else 0,
    }
    # 直方图分桶(0.005 一档)
    lo = min(gaps); hi = max(gaps)
    step = 0.01
    start = (int(lo / step) - (1 if lo % step != 0 else 0)) * step
    bins = []
    v = start
    while v < hi:
        n = sum(1 for g in gaps if v <= g < v + step)
        bins.append({"lo": round(v, 3), "hi": round(v + step, 3), "n": n})
        v = round(v + step, 4)
    # 附加分析: 开仓权利金、留存率、分档
    cred = [(r["ATM开仓"] - r["ATM-0.1开仓"]) for r in rows]
    cost = [(r["ATM平仓"] - r["ATM-0.1平仓"]) for r in rows]
    capr = [g / c if c else 0 for g, c in zip(gaps, cred)]
    order = sorted(range(len(rows)), key=lambda i: cred[i])
    k = len(order) // 3
    terc = []
    for label, idxs in (("低权利金", order[:k]), ("中", order[k:2 * k]), ("高权利金", order[2 * k:])):
        gs = [gaps[i] for i in idxs]
        terc.append({"label": label, "credit": st.mean(cred[i] for i in idxs),
                     "gap": st.mean(gs), "win": sum(1 for g in gs if g > 0) / len(gs),
                     "capture": st.mean(capr[i] for i in idxs)})
    extra = {
        "credit_mean": st.mean(cred), "credit_median": st.median(cred),
        "credit_min": min(cred), "credit_max": max(cred),
        "cost_mean": st.mean(cost), "cost_median": st.median(cost),
        "capture_mean": st.mean(capr), "capture_median": st.median(capr),
        "capture_win": st.mean([c for c, g in zip(capr, gaps) if g > 0]),
        "capture_loss": st.mean([-c for c, g in zip(capr, gaps) if g <= 0]),
        "corr": st.correlation(cred, gaps),
        "tercile": terc,
        "max_loss_per": min(r["单组盈亏元"] for r in rows),
        "fee_per": 10.0,
    }
    payload = {"rows": rows, "stats": stats, "extra": extra,
               "hist": [b for b in bins if b["n"] > 0]}
    json.dump(payload, open(os.path.join(OUT, "profit_gap.json"), "w"), ensure_ascii=False, indent=1)
    import csv
    with open(os.path.join(OUT, "profit_gap.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("轮数", len(rows))
    print("盈利价差额: 均值 %.4f 中位 %.4f 最小 %.4f 最大 %.4f 标准差 %.4f 胜率 %.1f%%" %
          (stats["mean"], stats["median"], stats["min"], stats["max"], stats["std"], stats["win"] * 100))
    print("分位: p10 %.4f p25 %.4f p75 %.4f p90 %.4f" % (stats["p10"], stats["p25"], stats["p75"], stats["p90"]))
    print("前 5 轮:", [(r["开仓日"], r["盈利价差额"]) for r in rows[:5]])
    print("调整过的轮次:", sum(1 for r in rows if r["调整"]))


if __name__ == "__main__":
    main()
