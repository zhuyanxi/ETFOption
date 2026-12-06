# -*- coding: utf-8 -*-
"""plan_pb60 每轮「开仓权利金获得额」= ATM开仓价 − ATM-0.1开仓价."""
import csv
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")


def main():
    src = json.load(open(os.path.join(OUT, "profit_gap.json"), encoding="utf-8"))
    rows = []
    for r in src["rows"]:
        credit = round(r["ATM开仓"] - r["ATM-0.1开仓"], 4)
        rows.append({
            "轮次": r["轮次"], "开仓日": r["开仓日"], "平仓日": r["平仓日"],
            "ATM开仓": r["ATM开仓"], "ATM-0.1开仓": r["ATM-0.1开仓"],
            "开仓权利金获得额": credit,
            "每组合约数": 1, "开仓权利金(元/组)": round(credit * 10000, 0),
            "占宽度比例": round(credit / 0.1, 4),
            "行权价": r["行权价"], "标的开盘": r["标的开盘"] if "标的开盘" in r else None,
        })
    # 兼容: profit_gap.json 没有标的价, 用 backtest 数据补
    cred = [r["开仓权利金获得额"] for r in rows]
    s = sorted(cred)

    def q(p):
        return s[min(len(s) - 1, int(p * len(s)))]

    stats = {
        "n": len(cred), "mean": st.mean(cred), "median": st.median(cred), "std": st.stdev(cred),
        "min": min(cred), "max": max(cred),
        "p10": q(0.10), "p25": q(0.25), "p75": q(0.75), "p90": q(0.90),
        "sum_yuan": sum(cred) * 10000,
        "avg_yuan": st.mean(cred) * 10000,
        "ratio_mean": st.mean(cred) / 0.1, "ratio_min": min(cred) / 0.1, "ratio_max": max(cred) / 0.1,
    }
    # 逐年均值
    by_year = {}
    for r in rows:
        by_year.setdefault(r["开仓日"][:4], []).append(r["开仓权利金获得额"])
    yearly = [{"year": y, "n": len(v), "mean": st.mean(v)} for y, v in sorted(by_year.items())]
    # 直方图: 0.002 一档
    step = 0.002
    lo, hi = min(cred), max(cred)
    start = (int(lo / step)) * step
    bins = []
    v = start
    while v < hi:
        n = sum(1 for g in cred if v <= g < v + step)
        if n:
            bins.append({"lo": round(v, 3), "hi": round(v + step, 3), "n": n})
        v = round(v + step, 4)
    payload = {"rows": rows, "stats": stats, "yearly": yearly, "hist": bins}
    json.dump(payload, open(os.path.join(OUT, "entry_premium.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "entry_premium.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("n", len(cred))
    print("开仓权利金获得额: 均值 %.4f 中位 %.4f 标准差 %.4f 最小 %.4f 最大 %.4f" %
          (stats["mean"], stats["median"], stats["std"], stats["min"], stats["max"]))
    print("分位: p10 %.4f p25 %.4f p75 %.4f p90 %.4f" % (stats["p10"], stats["p25"], stats["p75"], stats["p90"]))
    print("占宽度: %.1f%% ~ %.1f%% (均值 %.1f%%)" % (stats["ratio_min"]*100, stats["ratio_max"]*100, stats["ratio_mean"]*100))
    print("元/组: 均值 %.0f 最小 %.0f 最大 %.0f" % (stats["avg_yuan"], stats["min"]*10000, stats["max"]*10000))
    print("逐年:", [(y["year"], round(y["mean"],4)) for y in yearly])


if __name__ == "__main__":
    main()
