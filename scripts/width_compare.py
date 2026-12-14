# -*- coding: utf-8 -*-
"""宽度对比报告: 买入腿价差 0.10 vs 0.15 (同一 PB/权利金/保证金/上限/滑点)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "webui"))
OUT = os.path.join(ROOT, "output")

import core  # noqa: E402

BASE = dict(pb_pct=0.60, credit=0.30, frac=0.50, max_lots=5000, slip=2)


def main():
    a = core.run(**BASE, width=0.10)
    b = core.run(**BASE, width=0.15)

    # 稳健性网格
    grid = []
    for pb in (0.55, 0.60, 0.65):
        for cr in (0.25, 0.30, 0.35):
            x = core.run(pb_pct=pb, credit=cr, frac=0.50, max_lots=5000, slip=2, width=0.10)
            y = core.run(pb_pct=pb, credit=cr, frac=0.50, max_lots=5000, slip=2, width=0.15)
            grid.append({"pb": int(pb * 100), "cr": int(cr * 100),
                         "a": round(x["kpi"]["final"]), "b": round(y["kpi"]["final"]),
                         "a_dd": round(x["kpi"]["ddp"] * 100, 1), "b_dd": round(y["kpi"]["ddp"] * 100, 1),
                         "a_cagr": round(x["kpi"]["cagr"] * 100, 1), "b_cagr": round(y["kpi"]["cagr"] * 100, 1),
                         "win": "0.15" if y["kpi"]["final"] > x["kpi"]["final"] else "0.10"})
    # 绝对权利金对齐
    abs_rows = []
    for abs_cr in (300, 375, 450):
        rows = []
        for w in (0.10, 0.15):
            d = core.run(pb_pct=0.60, credit=abs_cr / (w * 10000), frac=0.50, max_lots=5000, slip=2, width=w)
            k = d["kpi"]
            rows.append({"w": w, "cr": abs_cr / (w * 10000), "final": round(k["final"]),
                         "cagr": round(k["cagr"] * 100, 1), "dd": round(k["ddp"] * 100, 1),
                         "rounds": k["rounds"], "per": round(k["per_mean"], 1)})
        abs_rows.append({"abs": abs_cr, "rows": rows})
    # 保证金敏感性
    margin_rows = []
    for fr in (0.30, 0.50, 0.70):
        x = core.run(pb_pct=0.60, credit=0.30, frac=fr, max_lots=5000, slip=2, width=0.10)["kpi"]
        y = core.run(pb_pct=0.60, credit=0.30, frac=fr, max_lots=5000, slip=2, width=0.15)["kpi"]
        margin_rows.append({"fr": int(fr * 100),
                            "a": round(x["final"]), "a_dd": round(x["ddp"] * 100, 1), "a_cagr": round(x["cagr"] * 100, 1),
                            "b": round(y["final"]), "b_dd": round(y["ddp"] * 100, 1), "b_cagr": round(y["cagr"] * 100, 1)})

    payload = {
        "a": {"kpi": a["kpi"], "yearly": a["yearly"], "equity": a["equity"][::2] + [a["equity"][-1]],
              "dd_peak": a["dd_peak_day"], "dd_day": a["dd_day"]},
        "b": {"kpi": b["kpi"], "yearly": b["yearly"], "equity": b["equity"][::2] + [b["equity"][-1]],
              "dd_peak": b["dd_peak_day"], "dd_day": b["dd_day"]},
        "grid": grid, "abs": abs_rows, "margin": margin_rows, "base": BASE,
    }
    json.dump(payload, open(os.path.join(OUT, "width_compare.json"), "w"), ensure_ascii=False)
    print("a final", round(a["kpi"]["final"]), "b final", round(b["kpi"]["final"]))
    print("grid wins:", sum(1 for g in grid if g["win"] == "0.15"), "/", len(grid))


if __name__ == "__main__":
    main()
