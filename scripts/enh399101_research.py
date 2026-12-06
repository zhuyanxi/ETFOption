# -*- coding: utf-8 -*-
"""399101 增强策略 —— 单因子 IC / 分层收益研究.

输出: output/enh399101_research.json  (单因子 IC、分组收益、因子相关性)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enh399101_lib as L

RESEARCH_FACTORS = ["size", "bp", "ep", "sp", "cfp", "roe", "gpm", "lever", "np_g", "rev_g"]
LABEL = {
    "size": "小市值 (-ln流通市值)", "bp": "BP (净资产/价格)", "ep": "EP (TTM净利/价格)",
    "sp": "SP (TTM营收/价格)", "cfp": "CFP (TTM经营现金流/价格)",
    "roe": "ROE (TTM)", "gpm": "毛利率", "lever": "低杠杆 (-负债率)",
    "np_g": "净利增速 (TTM同比)", "rev_g": "营收增速 (TTM同比)",
}


def ic_table(snap, factors, min_n=100):
    rows = []
    for f in factors:
        ics = []
        for d, g in snap.groupby("signal"):
            g = g.dropna(subset=[f, "fwd_ret"])
            if len(g) < min_n:
                continue
            ic = g[f].rank().corr(g["fwd_ret"].rank())
            if not np.isnan(ic):
                ics.append(ic)
        ics = np.array(ics)
        t = ics.mean() / (ics.std(ddof=1) / np.sqrt(len(ics))) if len(ics) > 2 else np.nan
        rows.append({
            "factor": f, "label": LABEL.get(f, f),
            "n_periods": int(len(ics)),
            "ic_mean": float(ics.mean()), "ic_std": float(ics.std(ddof=1)),
            "ic_ir": float(ics.mean() / ics.std(ddof=1)) if ics.std(ddof=1) else None,
            "t_stat": float(t), "ic_pos_ratio": float((ics > 0).mean()),
            "ic_min": float(ics.min()), "ic_max": float(ics.max()),
        })
    return rows


def quantile_table(snap, factors, q=5):
    out = []
    for f in factors:
        groups = {i: [] for i in range(1, q + 1)}
        univ = []
        for d, g in snap.groupby("signal"):
            g = g.dropna(subset=[f, "fwd_ret"])
            if len(g) < 100:
                continue
            try:
                grp = pd.qcut(g[f], q, labels=False, duplicates="drop")
            except ValueError:
                continue
            for i in range(q):
                v = g.loc[grp == i, "fwd_ret"]
                if len(v):
                    groups[i + 1].append(v.mean())
            univ.append(g["fwd_ret"].mean())
        rec = {"factor": f, "label": LABEL.get(f, f), "q": q,
               "groups": {str(k): {"mean_ret": float(np.mean(v)),
                                   "win_rate": float(np.mean([x > 0 for x in v])),
                                   "n": len(v)}
                          for k, v in groups.items() if v}}
        rec["universe_mean"] = float(np.mean(univ))
        rec["top_minus_bottom"] = float(np.mean(groups[q]) - np.mean(groups[1]))
        rec["top_minus_universe"] = float(np.mean(groups[q]) - rec["universe_mean"])
        out.append(rec)
    return out


def factor_correlation(snap, factors):
    zs = {}
    for d, g in snap.groupby("signal"):
        if len(g) < 100:
            continue
        for f in factors:
            z = g[f].rank(pct=True)
            zs.setdefault(f, []).append(z.values)
        if "trade_date" not in zs:
            zs["trade_date"] = []
        zs["trade_date"].append(d)
    mat = pd.DataFrame({f: np.concatenate(zs[f]) for f in factors})
    return mat.corr(method="spearman").round(3).to_dict()


def main():
    res = {"meta": {}, "monthly": {}, "weekly": {}, "factors": RESEARCH_FACTORS,
           "labels": LABEL}
    for freq, key in (("M", "monthly"), ("W", "weekly")):
        snap = L.build_snapshots(freq)
        el = L.eligible(snap)
        res[key]["n_signals"] = int(el.signal.nunique())
        res[key]["n_obs"] = int(len(el))
        res[key]["range"] = [str(el.signal.min().date()), str(el.signal.max().date())]
        res[key]["ic"] = ic_table(el, RESEARCH_FACTORS)
        res[key]["quantile"] = quantile_table(el, RESEARCH_FACTORS)
        print(f"===== {freq} 调仓: {res[key]['n_signals']} 期, {len(el)} obs =====")
        print(pd.DataFrame(res[key]["ic"])[["factor", "ic_mean", "ic_ir", "t_stat",
                                            "ic_pos_ratio", "n_periods"]].to_string(index=False))
        print(pd.DataFrame([{**{"factor": q["factor"]},
                             "bottom": q["groups"][str(q["q"])]["mean_ret"],
                             **{f"Q{k}": v["mean_ret"] for k, v in q["groups"].items()},
                             "top_minus_bottom": q["top_minus_bottom"]}
                            for q in res[key]["quantile"]]).to_string(index=False))
    res["corr"] = factor_correlation(L.eligible(L.build_snapshots("M")), RESEARCH_FACTORS)
    path = os.path.join(L.OUT, "enh399101_research.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("saved", path)


if __name__ == "__main__":
    main()
