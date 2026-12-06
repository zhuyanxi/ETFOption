# -*- coding: utf-8 -*-
"""399101 中小综指增强策略 —— 回测引擎.

- 信号: 周期末收盘计算因子打分, 次日开盘调仓
- 组合: 因子综合得分 TopN 等权
- 成本: 单边成本 bps (含佣金/印花税/冲击成本), 按换手计算
- 基准: 399101 指数 + 等权全成分股组合
输出: output/enh399101_backtest.json + output/enh399101_nav.csv
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enh399101_lib as L

# 策略变体 (factor -> weight, 因子值越大越好)
VARIANTS = {
    "size_only":   {"size": 1.0},
    "value_only":  {"bp": 0.40, "sp": 0.30, "cfp": 0.30},
    "size_value":  {"size": 0.40, "bp": 0.20, "sp": 0.15, "cfp": 0.15, "ep": 0.10},
    "size_value_q": {"size": 0.35, "bp": 0.18, "sp": 0.12, "cfp": 0.12, "ep": 0.08,
                     "roe": 0.10, "lever": 0.05},
    "multi":       {"size": 0.35, "bp": 0.18, "sp": 0.12, "cfp": 0.12, "ep": 0.08,
                    "roe": 0.08, "lever": 0.04, "np_g": 0.03},
    "multi_eq":    {"size": 1 / 8, "bp": 1 / 8, "ep": 1 / 8, "roe": 1 / 8,
                    "gpm": 1 / 8, "lever": 1 / 8, "np_g": 1 / 8, "rev_g": 1 / 8},
}
VARIANT_LABEL = {
    "size_only": "纯小市值因子", "value_only": "纯价值因子",
    "size_value": "小市值+价值 (核心)", "size_value_q": "小市值+价值+质量",
    "multi": "小市值+价值+质量+成长 (主策略)", "multi_eq": "等权全因子",
}
RF = 0.02


def load_state():
    piv = L.load_pivots()
    idx = L.load_calendar()
    codes = list(piv["close"].columns)
    return piv, idx, codes


def limit_buyable(piv):
    """执行日开盘是否可买入: 开盘涨幅 <= 9.5% (主板 10% 涨跌停)."""
    op = piv["open"]
    pc = piv["close"].shift(1)
    return (op / pc - 1) <= 0.095


def add_zscores(snap):
    """按调仓日横截面, 对每个因子做 winsorize + zscore (向量化, 只做一次)."""
    snap = snap.sort_values("signal").copy()
    for f in ["size", "bp", "ep", "sp", "cfp", "roe", "gpm", "lever", "np_g", "rev_g"]:
        snap[f + "_z"] = snap.groupby("signal", sort=False)[f].transform(L.cs_z)
    return snap


def add_score(snap, weights):
    s = None
    for f, w in weights.items():
        col = snap[f + "_z"] * w
        s = col if s is None else s + col
    snap = snap.copy()
    snap["score"] = s
    return snap


def build_positions(snap_scored, topn, buyable):
    holdings = {}
    for d, g in snap_scored.groupby("signal", sort=True):
        eg = g[(g["listed"] >= 250) & (g["amt20"] >= 1e7) & (g["close_raw"] >= 2.0)]
        eg = eg[eg["tradable"] == True]
        if not len(eg):
            holdings[d] = []
            continue
        cand = eg.sort_values("score", ascending=False)["stock_code"].tolist()
        exec_day = eg["exec"].iloc[0]
        can = buyable.loc[exec_day]
        sel = [c for c in cand if bool(can.get(c, False))][:topn]
        holdings[d] = sel
    return holdings


def nav_from_holdings(piv, sig_exec, holdings, cost_side=0.0015, nav_hint=""):
    dates = piv["close"].index
    pos_of = {d: i for i, d in enumerate(dates)}
    codes = list(piv["close"].columns)
    col = {c: i for i, c in enumerate(codes)}
    open_m = piv["open_hfq_ff"].values
    close_m = piv["close_hfq_ff"].values
    signals = list(sig_exec.index)

    nav = pd.Series(index=dates, dtype="float64")
    d0 = pos_of[sig_exec.iloc[0]]
    nav.iloc[d0] = 1.0
    cur = 1.0
    turnover = []
    for k, sig in enumerate(signals):
        exec_d = sig_exec.iloc[k]
        d0 = pos_of[exec_d]
        d1 = pos_of[sig_exec.iloc[k + 1]] if k + 1 < len(signals) else len(dates) - 1
        sel = holdings.get(sig) or []
        if not sel:
            continue
        cols = np.array([col[c] for c in sel])
        entry = open_m[d0, cols]
        ok = ~np.isnan(entry) & (entry > 0)
        sel = [c for c, o in zip(sel, ok) if o]
        cols = cols[ok]
        entry = entry[ok]
        if not len(sel):
            continue
        w = np.ones(len(sel)) / len(sel)
        day_pos = np.arange(d0 + 1, d1)
        if len(day_pos):
            rel = close_m[np.ix_(day_pos, cols)] / entry
            nav.iloc[day_pos] = cur * (rel @ w)
        exit_px = open_m[d1, cols]
        exit_px = np.where(np.isnan(exit_px), close_m[d1 - 1, cols], exit_px)
        exit_rel = exit_px / entry
        ev = float(exit_rel @ w)
        exit_val = cur * ev
        w_drift = exit_rel * w / ev if ev else w
        if k + 1 < len(signals):
            nxt = [c for c in (holdings.get(signals[k + 1]) or [])
                   if not np.isnan(open_m[d1, col[c]])]
            if nxt:
                w_new = pd.Series(1.0 / len(nxt), index=nxt)
                w_old = pd.Series(w_drift, index=sel)
                allc = w_old.index.union(w_new.index)
                one_way = 0.5 * (w_new.reindex(allc, fill_value=0.0)
                                 - w_old.reindex(allc, fill_value=0.0)).abs().sum()
            else:
                one_way = 1.0
        else:
            one_way = 0.0
        cost = 2.0 * one_way * cost_side
        nav.iloc[d1] = exit_val * (1.0 - cost)
        cur = nav.iloc[d1]
        turnover.append({"period": k, "signal": str(pd.Timestamp(sig).date()),
                         "exec": str(pd.Timestamp(exec_d).date()),
                         "one_way_turnover": float(one_way),
                         "cost_pct": float(cost * 100), "n_hold": len(sel)})
    return nav.ffill().dropna(), pd.DataFrame(turnover)


def run_equal_weight(piv, snap, cost_side=0.0015):
    sig_exec = snap.groupby("signal", sort=True)["exec"].first()
    holdings = {}
    for d, g in snap.groupby("signal", sort=True):
        eg = g[(g["listed"] >= 250) & (g["amt20"] >= 1e7) & (g["close_raw"] >= 2.0)]
        eg = eg[eg["tradable"] == True]
        holdings[d] = list(eg["stock_code"])
    return nav_from_holdings(piv, sig_exec, holdings, cost_side=cost_side)[0]


def split_metrics(nav, bench):
    return metrics(nav, bench)


def metrics(nav, bench, rf=RF):
    nav = nav.dropna()
    bench = bench.reindex(nav.index).ffill()
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    total = nav.iloc[-1] / nav.iloc[0] - 1
    cagr = (1 + total) ** (1 / yrs) - 1
    ret = nav.pct_change().dropna()
    vol = ret.std() * np.sqrt(L.TRADING_DAYS)
    sharpe = (cagr - rf) / vol if vol else None
    mdd = float((nav / nav.cummax() - 1).min())
    b_cagr = (bench.iloc[-1] / bench.iloc[0]) ** (1 / yrs) - 1
    ex = ret - bench.pct_change().reindex(ret.index).fillna(0)
    te = ex.std() * np.sqrt(L.TRADING_DAYS)
    excess_ann = cagr - b_cagr
    ir = excess_ann / te if te else None
    return {
        "start": str(nav.index[0].date()), "end": str(nav.index[-1].date()),
        "years": round(yrs, 2), "total": round(float(total), 4),
        "cagr": round(float(cagr), 4), "vol": round(float(vol), 4),
        "sharpe": round(float(sharpe), 3) if sharpe else None,
        "mdd": round(mdd, 4), "calmar": round(float(cagr / abs(mdd)), 3) if mdd else None,
        "bench_cagr": round(float(b_cagr), 4),
        "excess_cagr": round(float(excess_ann), 4),
        "tracking_error": round(float(te), 4),
        "ir": round(float(ir), 3) if ir else None,
        "win_rate_excess": round(float((ex.resample("ME").sum() > 0).mean()), 3),
    }


def main():
    piv, idx, codes = load_state()
    idx_close = idx["close"].astype(float)
    results = {"meta": {"rf": RF, "topn_default": 50,
                        "cost_side": 0.0015, "variants": list(VARIANTS.keys()),
                        "labels": VARIANT_LABEL,
                        "universe": "当前 956 只成分股 (2026-12-01 时点样本)",
                        "start": "2009-01-01"},
               "columns": ["variant", "freq", "topn", "cost_side", "cagr", "vol",
                           "sharpe", "mdd", "excess_cagr", "te", "ir", "turnover_annual"],
               "grid": [], "navs": {}, "turnover": {}, "periods": {}}
    buyable = limit_buyable(piv)

    for freq in ("M", "W"):
        snap = L.build_snapshots(freq)
        snap = add_zscores(snap)
        sig_exec = snap.groupby("signal", sort=True)["exec"].first()
        first_exec = sig_exec.iloc[0]
        bench = idx_close.loc[idx_close.index >= first_exec]
        bench = bench / bench.iloc[0]
        eq_nav = run_equal_weight(piv, snap)
        results.setdefault("bench_equal_weight", {})[freq] = metrics(eq_nav, bench)
        results["navs"][f"bench_index_{freq}"] = {str(d.date()): round(float(v), 6)
                                                  for d, v in bench.items()}
        results["navs"][f"bench_equal_weight_{freq}"] = {
            str(d.date()): round(float(v), 6) for d, v in eq_nav.items()}
        print(freq, "equal-weight:", json.dumps(results["bench_equal_weight"][freq]), flush=True)

        for vname, wts in VARIANTS.items():
            snap_v = add_score(snap, wts)
            topns = (20, 30, 50, 80, 100) if vname in ("size_value", "multi") else (50,)
            for topn in topns:
                holdings = build_positions(snap_v, topn, buyable)
                nav, tr = nav_from_holdings(piv, sig_exec, holdings)
                m = metrics(nav, bench)
                ann = 1.0 if freq == "M" else 4.6
                to = float(tr["one_way_turnover"].mean() * ann) if len(tr) else None
                rec = {"variant": vname, "freq": freq, "topn": topn,
                       "cost_side": 0.0015, **m,
                       "turnover_annual": round(to, 3) if to else None}
                results["grid"].append(rec)
                key = f"{vname}_{freq}_{topn}"
                results["navs"][key] = {str(d.date()): round(float(v), 6)
                                        for d, v in nav.items()}
                if vname == "multi" and topn == 50:
                    results["turnover"][freq] = tr.to_dict(orient="records")
                print(json.dumps(rec, ensure_ascii=False), flush=True)

    # 成本敏感性 (主策略 multi, M/W, topn=50)
    sens = []
    for freq in ("M", "W"):
        snap = L.build_snapshots(freq)
        snap = add_zscores(snap)
        snap_v = add_score(snap, VARIANTS["multi"])
        sig_exec = snap.groupby("signal", sort=True)["exec"].first()
        first_exec = sig_exec.iloc[0]
        bench = idx_close.loc[idx_close.index >= first_exec]
        bench = bench / bench.iloc[0]
        holdings = build_positions(snap_v, 50, buyable)
        for c in (0.0005, 0.001, 0.0015, 0.0025, 0.004):
            nav, _ = nav_from_holdings(piv, sig_exec, holdings, cost_side=c)
            m = metrics(nav, bench)
            sens.append({"freq": freq, "cost_side": c, **m})
        print("cost sens done", freq, flush=True)
    # 小市值权重敏感性: size 权重 a, 其余财务因子按比例分配
    fin = {"bp": 0.20, "sp": 0.15, "cfp": 0.15, "ep": 0.10, "roe": 0.20,
           "lever": 0.10, "np_g": 0.10}
    fin_sum = sum(fin.values())
    wsens = []
    for freq in ("M",):
        snap = L.build_snapshots(freq)
        snap = add_zscores(snap)
        sig_exec = snap.groupby("signal", sort=True)["exec"].first()
        first_exec = sig_exec.iloc[0]
        bench = idx_close.loc[idx_close.index >= first_exec]
        bench = bench / bench.iloc[0]
        for a in (0.0, 0.2, 0.35, 0.5, 0.65, 0.8, 1.0):
            wts = {"size": a}
            wts.update({k: v / fin_sum * (1 - a) for k, v in fin.items()})
            snap_v = add_score(snap, wts)
            holdings = build_positions(snap_v, 50, buyable)
            nav, tr = nav_from_holdings(piv, sig_exec, holdings)
            m = metrics(nav, bench)
            wsens.append({"size_weight": a, "weights": wts, **m,
                          "turnover_annual": float(tr["one_way_turnover"].mean())})
            print("wsens", a, round(m["cagr"], 3), round(m["ir"], 2), flush=True)
    results["weight_sensitivity"] = wsens

    results["cost_sensitivity"] = sens
    with open(os.path.join(L.OUT, "enh399101_backtest.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False)
    print("saved", os.path.join(L.OUT, "enh399101_backtest.json"))


if __name__ == "__main__":
    main()