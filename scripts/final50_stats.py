# -*- coding: utf-8 -*-
"""最终报告: 50% 保证金 + 连续持仓 + 30% 冷却(一轮)."""
import calendar
import datetime as dt
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
INIT = 300000.0


def main():
    d = json.load(open(os.path.join(OUT, "combo.json"), encoding="utf-8"))["f50"]
    eq = json.load(open(os.path.join(OUT, "combo_eq.json"), encoding="utf-8"))["f50"]
    tr = d["trades"]

    # 基础统计
    per = [t["单组盈亏"] for t in tr]
    wins = [p for p in per if p > 0]
    loss = [p for p in per if p <= 0]
    hold = [(dt.date.fromisoformat(t["平仓日"]) - dt.date.fromisoformat(t["开仓日"])).days for t in tr]
    days_in_market = sum(hold)
    # 交易日总数
    cal_start = dt.date.fromisoformat(tr[0]["开仓日"])
    cal_end = dt.date.fromisoformat(tr[-1]["平仓日"])
    # 月度收益
    monthly = {}
    for day, v in eq:
        monthly[day[:7]] = v
    keys = sorted(monthly)
    mrets = []
    for i in range(1, len(keys)):
        prev = monthly[keys[i - 1]]
        cur = monthly[keys[i]]
        mrets.append((keys[i], cur / prev - 1))
    # 逐轮表
    rounds = []
    for i, t in enumerate(tr, 1):
        rounds.append({"i": i, "in": t["开仓日"], "out": t["平仓日"], "exp": t["到期月"],
                       "k1": t["行权价"], "k2": t["低腿"], "lots": t["组数"], "ratio": t["权利金/宽度"],
                       "s_in": t["标的开仓"], "s_out": t["标的平仓"], "per": t["单组盈亏"],
                       "pnl": t["盈亏"], "cap": t["开仓资金"], "pb": t["PB分位"]})
    # 逐年
    by = {}
    for i, t in enumerate(tr):
        y = t["开仓日"][:4]
        by.setdefault(y, {"pnl": 0.0, "n": 0, "win": 0})
        by[y]["pnl"] += t["盈亏"]
        by[y]["n"] += 1
        by[y]["win"] += 1 if t["盈亏"] > 0 else 0
    yearly = [{"year": y, "pnl": v["pnl"], "n": v["n"], "win": v["win"] / v["n"]} for y, v in sorted(by.items())]
    # 最好/最差
    best = sorted(tr, key=lambda t: -t["盈亏"])[:5]
    worst = sorted(tr, key=lambda t: t["盈亏"])[:5]
    # 回撤episode
    peak, peak_day = INIT, eq[0][0]
    ddv, dd_day, dd_peak_day = 0, None, None
    cur_peak_day = eq[0][0]
    cur_peak = INIT
    for day, v in eq:
        if v > cur_peak:
            cur_peak = v
            cur_peak_day = day
        if cur_peak - v > ddv:
            ddv = cur_peak - v
            dd_day = day
            dd_peak_day = cur_peak_day
    payload = {
        "final": d["final"], "cagr": d["cagr"], "ddp": d["ddp"], "dd": d["dd"],
        "rounds": len(tr), "win": len(wins) / len(tr), "win_n": len(wins),
        "max_lots": max(t["组数"] for t in tr),
        "min_lots": min(t["组数"] for t in tr),
        "hold_days": days_in_market, "avg_hold": st.mean(hold),
        "per_mean": st.mean(per), "per_median": st.median(per),
        "per_win": st.mean(wins), "per_loss": st.mean(loss),
        "per_best": max(per), "per_worst": min(per),
        "monthly_mean": st.mean([r for _, r in mrets]), "monthly_std": st.stdev([r for _, r in mrets]),
        "monthly_pos": sum(1 for _, r in mrets if r > 0) / len(mrets),
        "mrets": mrets,
        "rounds_data": rounds, "yearly": yearly,
        "brakes": d["brakes"],
        "best": [{"d": t["开仓日"], "pnl": t["盈亏"], "lots": t["组数"], "per": t["单组盈亏"]} for t in best],
        "worst": [{"d": t["开仓日"], "pnl": t["盈亏"], "lots": t["组数"], "per": t["单组盈亏"]} for t in worst],
        "dd_peak_day": dd_peak_day, "dd_day": dd_day, "dd_val": ddv,
        "eq": eq[::2] + [eq[-1]],
        "start": eq[0][0], "end": eq[-1][0],
    }
    json.dump(payload, open(os.path.join(OUT, "final_50.json"), "w"), ensure_ascii=False, indent=1)
    print("轮数", len(tr), "期末 %.0f 年化 %.1f%% 回撤 %.1f%% 单组均值 %.1f 中位 %.1f" % (
        d["final"], d["cagr"] * 100, d["ddp"] * 100, payload["per_mean"], payload["per_median"]))
    print("月度: 均值 %.2f%% 标准差 %.2f%% 上涨月占比 %.0f%% (%d 个月)" % (
        payload["monthly_mean"] * 100, payload["monthly_std"] * 100, payload["monthly_pos"] * 100, len(mrets)))
    print("回撤: 峰值日 %s 谷底日 %s" % (dd_peak_day, dd_day))
    print("最好:", [(x["d"], round(x["pnl"])) for x in payload["best"]])
    print("最差:", [(x["d"], round(x["pnl"])) for x in payload["worst"]])


if __name__ == "__main__":
    main()
