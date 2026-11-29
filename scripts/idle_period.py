# -*- coding: utf-8 -*-
"""plan_pb60 空仓期(非持仓周期)的标的 OHLC 与分布."""
import csv
import json
import os
import sqlite3
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")


def hist_of(vals, bins):
    out = []
    for lo, hi in bins:
        n = sum(1 for v in vals if lo <= v < hi)
        out.append({"lo": lo, "hi": hi, "n": n})
    return out


def main():
    plan = json.load(open(os.path.join(OUT, "plan_pb60.json"), encoding="utf-8"))
    rounds = plan["rounds"]
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    bars = [dict(r) for r in con.execute(
        "SELECT trade_date, open, high, low, close FROM etf_daily ORDER BY trade_date")]
    con.close()
    idx = {b["trade_date"]: i for i, b in enumerate(bars)}

    gaps = []
    for k, (a, b) in enumerate(zip(rounds, rounds[1:]), 1):
        seg = bars[idx[a["exit"]] + 1: idx[b["entry"]]]
        if not seg:
            continue
        o = seg[0]["open"]; c = seg[-1]["close"]
        hi = max(x["high"] for x in seg); lo = min(x["low"] for x in seg)
        gaps.append({
            "序号": k, "前平仓日": a["exit"], "后开仓日": b["entry"],
            "空仓起始": seg[0]["trade_date"], "空仓结束": seg[-1]["trade_date"],
            "交易日": len(seg),
            "open": round(o, 3), "high": round(hi, 3), "low": round(lo, 3), "close": round(c, 3),
            "open-low": round(o - lo, 3),
            "close-open": round(c - o, 3),
            "high-open": round(hi - o, 3),
            "涨跌幅": round(c / o - 1, 5),
            "振幅": round((hi - lo) / o, 5),
        })
    for i, g in enumerate(gaps, 1):
        g["序号"] = i

    ol = [g["open-low"] for g in gaps]
    co = [g["close-open"] for g in gaps]
    ho = [g["high-open"] for g in gaps]
    up = [g for g in gaps if g["close-open"] > 0]

    bins_ol = [(0, 0.02), (0.02, 0.05), (0.05, 0.08), (0.08, 0.10), (0.10, 0.15),
               (0.15, 0.20), (0.20, 0.30), (0.30, 0.50), (0.50, 9)]
    bins_co = [(-9, -0.20), (-0.20, -0.10), (-0.10, -0.05), (-0.05, 0), (0, 0.05),
               (0.05, 0.10), (0.10, 0.20), (0.20, 9)]
    bins_ho = [(0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20), (0.20, 0.30), (0.30, 9)]

    payload = {
        "n": len(gaps),
        "days": sum(g["交易日"] for g in gaps),
        "total_days": idx[rounds[-1]["exit"]] - idx[rounds[0]["entry"]] + 1,
        "stats": {
            "ol_mean": st.mean(ol), "ol_median": st.median(ol), "ol_max": max(ol),
            "co_mean": st.mean(co), "co_median": st.median(co),
            "co_max": max(co), "co_min": min(co),
            "ho_mean": st.mean(ho), "ho_median": st.median(ho), "ho_max": max(ho),
            "up_share": len(up) / len(gaps),
        },
        "hist_ol": hist_of(ol, bins_ol),
        "hist_co": hist_of(co, bins_co),
        "hist_ho": hist_of(ho, bins_ho),
        "gaps": gaps,
        "longest": sorted(gaps, key=lambda g: -g["交易日"])[:8],
    }
    # 持仓期对比
    hold = []
    for r in rounds:
        seg = bars[idx[r["entry"]]: idx[r["exit"]] + 1]
        if seg:
            hold.append(seg[-1]["close"] / seg[0]["open"] - 1)
    payload["hold"] = {"n": len(hold), "mean": st.mean(hold),
                       "up_share": sum(1 for x in hold if x > 0) / len(hold)}

    def pack(gset):
        if not gset:
            return {"n": 0}
        return {"n": len(gset), "days": sum(g["交易日"] for g in gset),
                "ol_mean": st.mean(g["open-low"] for g in gset),
                "ol_median": st.median(g["open-low"] for g in gset),
                "co_mean": st.mean(g["close-open"] for g in gset),
                "co_median": st.median(g["close-open"] for g in gset),
                "up_share": sum(1 for g in gset if g["close-open"] > 0) / len(gset)}
    payload["short"] = pack([g for g in gaps if g["交易日"] <= 10])
    payload["long"] = pack([g for g in gaps if g["交易日"] > 10])

    json.dump(payload, open(os.path.join(OUT, "idle_period.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "idle_period_ohlc.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(gaps[0].keys()))
        w.writeheader()
        w.writerows(gaps)
    print("空仓段 %d, 共 %d 个交易日 (总 %d, 占 %.0f%%)" %
          (len(gaps), payload["days"], payload["total_days"], payload["days"] / payload["total_days"] * 100))
    print("open-low: mean %.3f median %.3f max %.3f" % (st.mean(ol), st.median(ol), max(ol)))
    print("close-open: mean %.3f median %.3f min %.3f max %.3f 上涨占比 %.0f%%" %
          (st.mean(co), st.median(co), min(co), max(co), len(up) / len(gaps) * 100))
    print("holding: n %d mean %.2f%% up %.0f%%" % (len(hold), st.mean(hold) * 100,
                                                   sum(1 for x in hold if x > 0) / len(hold) * 100))


if __name__ == "__main__":
    main()
