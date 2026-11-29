# -*- coding: utf-8 -*-
"""plan_pb60 每个持仓周期的标的(OHLC)统计."""
import csv
import json
import os
import sqlite3
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")


def main():
    plan = json.load(open(os.path.join(OUT, "plan_pb60.json"), encoding="utf-8"))
    rounds = plan["rounds"]
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(
        "SELECT trade_date, open, high, low, close FROM etf_daily ORDER BY trade_date")]
    con.close()

    period = []
    for r in rounds:
        seg = [x for x in rows if r["entry"] <= x["trade_date"] <= r["exit"]]
        if not seg:
            continue
        hi = max(seg, key=lambda x: x["high"])
        lo = min(seg, key=lambda x: x["low"])
        o = seg[0]["open"] if seg[0]["trade_date"] == r["entry"] else seg[0]["close"]
        c = seg[-1]["close"]
        period.append({
            "轮次": r.get("轮次") or len(period) + 1,
            "开仓日": r["entry"], "平仓日": r["exit"],
            "open": round(o, 3), "high": round(hi["high"], 3), "low": round(lo["low"], 3),
            "close": round(c, 3),
            "high_date": hi["trade_date"], "low_date": lo["trade_date"],
            "涨跌幅": round(c / o - 1, 5), "振幅": round((hi["high"] - lo["low"]) / o, 5),
            "交易日": len(seg),
            "组数": r["lots"], "策略盈亏": r["pnl"], "策略收益率": r["ret"],
            "行权价": round(r["K1"], 3), "低腿": round(r["K2"], 3),
        })
    for i, p in enumerate(period, 1):
        p["轮次"] = i

    rets = [p["涨跌幅"] for p in period]
    amps = [p["振幅"] for p in period]
    up = [p for p in period if p["涨跌幅"] > 0]
    down = [p for p in period if p["涨跌幅"] <= 0]
    stats = {
        "n": len(period),
        "ret_mean": st.mean(rets), "ret_median": st.median(rets),
        "ret_max": max(rets), "ret_min": min(rets),
        "amp_mean": st.mean(amps), "amp_median": st.median(amps), "amp_max": max(amps),
        "up_n": len(up), "down_n": len(down),
        "up_pnl": sum(p["策略盈亏"] for p in up), "down_pnl": sum(p["策略盈亏"] for p in down),
        "up_win": sum(1 for p in up if p["策略盈亏"] > 0) / len(up) if up else 0,
        "down_win": sum(1 for p in down if p["策略盈亏"] > 0) / len(down) if down else 0,
        "corr": st.correlation(rets, [p["策略盈亏"] for p in period]),
        "days_mean": st.mean([p["交易日"] for p in period]),
        "best": max(period, key=lambda p: p["涨跌幅"]),
        "worst": min(period, key=lambda p: p["涨跌幅"]),
        "most_amp": max(period, key=lambda p: p["振幅"]),
    }

    with open(os.path.join(OUT, "plan_pb60_period_ohlc.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(period[0].keys()))
        w.writeheader()
        w.writerows(period)
    json.dump({"period": period, "stats": stats},
              open(os.path.join(OUT, "plan_pb60_period_ohlc.json"), "w"), ensure_ascii=False, indent=1)
    print("周期数", len(period))
    print("平均涨跌 %.2f%% 中位 %.2f%% 平均振幅 %.2f%%" % (stats["ret_mean"]*100, stats["ret_median"]*100, stats["amp_mean"]*100))
    print("上涨 %d 周期(累计 %.0f), 下跌 %d 周期(累计 %.0f)" % (stats["up_n"], stats["up_pnl"], stats["down_n"], stats["down_pnl"]))
    print("最大涨 %.2f%% (%s) 最大跌 %.2f%% (%s)" % (stats["best"]["涨跌幅"]*100, stats["best"]["开仓日"], stats["worst"]["涨跌幅"]*100, stats["worst"]["开仓日"]))
    print("ETF 涨跌与策略盈亏相关 %.3f" % stats["corr"])


if __name__ == "__main__":
    main()
