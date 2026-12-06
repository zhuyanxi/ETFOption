# -*- coding: utf-8 -*-
"""399101 增强策略 —— 报告数据整理 (annual returns / subperiod / holdings / payload)."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enh399101_lib as L

RF = 0.02


def metrics_from_nav(nav, bench):
    nav = nav.dropna()
    bench = bench.reindex(nav.index).ffill().dropna()
    nav = nav.reindex(bench.index)
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    total = nav.iloc[-1] / nav.iloc[0] - 1
    cagr = (1 + total) ** (1 / yrs) - 1
    ret = nav.pct_change().dropna()
    vol = ret.std() * np.sqrt(L.TRADING_DAYS)
    mdd = float((nav / nav.cummax() - 1).min())
    b_cagr = (bench.iloc[-1] / bench.iloc[0]) ** (1 / yrs) - 1
    ex = ret - bench.pct_change().reindex(ret.index).fillna(0)
    te = ex.std() * np.sqrt(L.TRADING_DAYS)
    return {"cagr": float(cagr), "vol": float(vol), "mdd": float(mdd),
            "sharpe": float((cagr - RF) / vol) if vol else None,
            "bench_cagr": float(b_cagr), "excess": float(cagr - b_cagr),
            "te": float(te), "ir": float((cagr - b_cagr) / te) if te else None}


def to_series(d):
    s = pd.Series(d)
    s.index = pd.to_datetime(s.index)
    return s.sort_index().astype(float)


def main():
    with open(os.path.join(L.OUT, "enh399101_research.json"), encoding="utf-8") as f:
        research = json.load(f)
    with open(os.path.join(L.OUT, "enh399101_backtest.json"), encoding="utf-8") as f:
        bt = json.load(f)
    navs = bt["navs"]
    payload = {"research": research, "meta": bt["meta"]}

    # -------- 主策略净值
    main_key = "multi_M_50"
    main_nav = to_series(navs[main_key])
    main_w = to_series(navs["multi_W_50"])
    bench = to_series(navs["bench_index_M"])
    eq = to_series(navs["bench_equal_weight_M"])
    # 对齐到主策略日期
    idx = main_nav.index
    bench = bench.reindex(idx).ffill()
    eq = eq.reindex(idx).ffill()
    main_w = main_w.reindex(idx).ffill()
    for name, s in (("main", main_nav), ("main_w", main_w), ("bench", bench), ("eq", eq)):
        s = s / s.iloc[0]
        payload.setdefault("nav", {})[name] = {str(d.date()): round(float(v), 5)
                                               for d, v in s.items()}
    payload["dd"] = {str(d.date()): round(float(v), 5)
                     for d, v in (main_nav / main_nav.cummax() - 1).items()}

    # -------- 年度收益
    def yearly(s):
        s = s / s.iloc[0]
        y = s.groupby(s.index.year).last()
        prev = y.shift(1)
        prev.iloc[0] = 1.0
        return (y / prev - 1)

    y_main, y_bench = yearly(main_nav), yearly(bench)
    size_nav = to_series(navs["size_only_M_50"]).reindex(idx).ffill()
    y_size = yearly(size_nav)
    payload["yearly"] = [
        {"year": int(y), "strat": round(float(y_main[y]), 4),
         "size": round(float(y_size[y]) if y in y_size.index else np.nan, 4),
         "bench": round(float(y_bench[y]) if y in y_bench.index else np.nan, 4)}
        for y in y_main.index]

    # -------- 分区间
    periods = [("2009-2012", "2009-01-01", "2012-12-31"),
               ("2013-2016", "2013-01-01", "2016-12-31"),
               ("2017-2020", "2017-01-01", "2020-12-31"),
               ("2021-2026", "2021-01-01", "2026-12-31")]
    payload["subperiod"] = []
    for label, a, b in periods:
        n = main_nav[(main_nav.index >= a) & (main_nav.index <= b)]
        bb = bench[(bench.index >= a) & (bench.index <= b)]
        if len(n) < 30:
            continue
        m = metrics_from_nav(n / n.iloc[0], bb / bb.iloc[0])
        ns = size_nav[(size_nav.index >= a) & (size_nav.index <= b)]
        ms = metrics_from_nav(ns / ns.iloc[0], bb / bb.iloc[0])
        payload["subperiod"].append({"label": label,
                                     **{k: round(v, 4) if isinstance(v, float) else v
                                        for k, v in m.items()},
                                     "size_cagr": round(ms["cagr"], 4),
                                     "size_excess": round(ms["excess"], 4)})

    # -------- 变体对比表
    grid = pd.DataFrame(bt["grid"])
    payload["grid"] = grid.to_dict(orient="records")
    payload["labels"] = bt["meta"]["labels"]
    payload["bench_equal_weight"] = bt["bench_equal_weight"]

    # -------- 成本 / 权重敏感性
    payload["cost_sensitivity"] = bt["cost_sensitivity"]
    payload["weight_sensitivity"] = bt.get("weight_sensitivity", [])

    # -------- 最新持仓
    snap = L.build_snapshots("M")
    last = snap["signal"].max()
    g = snap[snap["signal"] == last]
    eg = g[(g["listed"] >= 250) & (g["amt20"] >= 1e7) & (g["close_raw"] >= 2.0)]
    eg = eg[eg["tradable"] == True]
    score = L.composite_score(eg, {"size": 0.35, "bp": 0.18, "sp": 0.12, "cfp": 0.12,
                                   "ep": 0.08, "roe": 0.08, "lever": 0.04, "np_g": 0.03})
    top = score.sort_values(ascending=False).head(20)
    cons = pd.read_csv(os.path.join(L.DATA, "399101_constituents.csv"),
                       dtype={"stock_code": str})
    info = cons.set_index("stock_code")
    rows = []
    for code, sc in top.items():
        row = eg[eg["stock_code"] == code].iloc[0]
        rows.append({"code": code, "name": info.loc[code, "stock_name"],
                     "industry": info.loc[code, "industry"],
                     "score": round(float(sc), 3),
                     "float_cap_yi": round(float(row["float_cap"]) / 1e8, 1),
                     "bp": round(float(row["bp"]), 3) if pd.notna(row["bp"]) else None,
                     "ep": round(float(row["ep"]), 4) if pd.notna(row["ep"]) else None,
                     "roe": round(float(row["roe"]) * 100, 1) if pd.notna(row["roe"]) else None,
                     "np_g": round(float(row["np_g"]) * 100, 1) if pd.notna(row["np_g"]) else None})
    payload["latest"] = {"signal": str(pd.Timestamp(last).date()),
                         "exec": str(pd.Timestamp(g["exec"].iloc[0]).date()),
                         "n_eligible": int(len(eg)), "top": rows}

    # -------- 换手
    payload["turnover"] = {k: bt["turnover"].get(k, []) for k in bt["turnover"]}

    out = os.path.join(L.OUT, "enh399101_payload.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print("saved", out, "size", os.path.getsize(out) / 1024, "KB")
    print("main cagr:", round((main_nav.iloc[-1] ** (1 / ((main_nav.index[-1] - main_nav.index[0]).days / 365.25)) - 1) * 100, 2), "%")


if __name__ == "__main__":
    main()