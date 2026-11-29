# -*- coding: utf-8 -*-
"""统计 plan_pb60 每个持仓周期的 open - low 分布."""
import csv
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
BINS = [(0, 0.02), (0.02, 0.05), (0.05, 0.08), (0.08, 0.10), (0.10, 0.15),
        (0.15, 0.20), (0.20, 0.30), (0.30, 1.00)]


def main():
    rows = list(csv.DictReader(open(os.path.join(OUT, "plan_pb60_period_ohlc.csv"), encoding="utf-8-sig")))
    for r in rows:
        r["o"] = float(r["open"]); r["l"] = float(r["low"]); r["c"] = float(r["close"])
        r["d"] = r["o"] - r["l"]; r["d_pct"] = r["d"] / r["o"]
        r["pnl"] = float(r["策略盈亏"]); r["ret"] = float(r["策略收益率"])

    d = [r["d"] for r in rows]
    p = [r["d_pct"] for r in rows]
    hist = []
    for lo, hi in BINS:
        g = [r for r in rows if lo <= r["d"] < hi]
        hist.append({"lo": lo, "hi": hi, "n": len(g),
                     "pnl": round(sum(r["pnl"] for r in g), 0),
                     "win": (sum(1 for r in g if r["pnl"] > 0) / len(g)) if g else None})
    groups = [(0, 0.05, "≤ 0.05"), (0.05, 0.10, "0.05 ~ 0.10"),
              (0.10, 0.20, "0.10 ~ 0.20"), (0.20, 9, "> 0.20")]
    cross = []
    for lo, hi, label in groups:
        g = [r for r in rows if lo <= r["d"] < hi]
        cross.append({"label": label, "n": len(g),
                      "win": sum(1 for r in g if r["pnl"] > 0) / len(g),
                      "pnl": round(sum(r["pnl"] for r in g)),
                      "avg_ret": st.mean(r["ret"] for r in g),
                      "worst": min(r["pnl"] for r in g)})

    qs = [0, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 1.0]
    sd = sorted(d)
    sp = sorted(p)
    pctile = [{"q": q, "v": sd[min(len(sd) - 1, int(q * len(sd)))],
               "vp": sp[min(len(sp) - 1, int(q * len(sp)))]} for q in qs]

    payload = {
        "n": len(rows),
        "stats": {"min": min(d), "max": max(d), "mean": st.mean(d), "median": st.median(d),
                  "std": st.stdev(d), "mean_pct": st.mean(p), "median_pct": st.median(p),
                  "max_pct": max(p)},
        "counts": {str(t): sum(1 for x in d if x > t) for t in (0.05, 0.10, 0.15, 0.20, 0.30)},
        "hist": hist, "cross": cross, "pctile": pctile,
        "worst": max(rows, key=lambda r: r["d"]),
        "smallest": min(rows, key=lambda r: r["d"]),
        "rows": [{k: r[k] for k in ("轮次", "开仓日", "平仓日", "open", "low", "close", "策略盈亏", "策略收益率")} |
                 {"d": round(r["d"], 3), "d_pct": round(r["d_pct"], 4)} for r in rows],
    }
    json.dump(payload, open(os.path.join(OUT, "open_low_dist.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "open_low_dist.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["区间", "周期数", "占比", "累计盈亏", "胜率"])
        for h in hist:
            w.writerow(["%0.2f~%0.2f" % (h["lo"], h["hi"]), h["n"], round(h["n"] / len(rows), 4),
                        h["pnl"], round(h["win"] or 0, 4)])
    print("n", len(d), "mean %.3f median %.3f min %.3f max %.3f" % (st.mean(d), st.median(d), min(d), max(d)))
    for h in hist:
        print("  %.2f~%.2f: %2d 个 (%.0f%%) 累计 %10.0f" % (h["lo"], h["hi"], h["n"], h["n"]/len(rows)*100, h["pnl"]))
    print("worst:", payload["worst"]["开仓日"], round(payload["worst"]["d"], 3))
    print("smallest:", payload["smallest"]["开仓日"], round(payload["smallest"]["d"], 3))


if __name__ == "__main__":
    main()
