# -*- coding: utf-8 -*-
"""V2+ 加持估值(PE/PB)与 IV 分位过滤.

基线: rule=to-expiry, exit_before=6, min_credit_ratio=0.30, 手续费 2.5
资金口径: 30 万, 保证金 1000/组, 占用 30%, 手数上限 200
"""
import bisect
import json
import os
import sqlite3

import backtest as bt
from capital_sim import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")

INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
FRAC, MAX_LOTS = 0.30, 200
START, END = "2015-03-02", "2026-11-27"
OOS_START = "2022-01-01"


def load_series():
    con = sqlite3.connect(DB)
    pe = [(r[0], r[1], r[2]) for r in
          con.execute("SELECT trade_date, pe_ttm, pb FROM index_valuation ORDER BY trade_date")]
    iv = [(r[0], r[1]) for r in
          con.execute("SELECT trade_date, iv30 FROM iv_atm ORDER BY trade_date")]
    con.close()
    return pe, iv


def make_pct(series, col, window, min_obs):
    """series: [(date, v1, v2)]; 返回 date -> 滚动分位(0~1)"""
    dates = [r[0] for r in series]
    vals = [r[col] for r in series]

    def f(d):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        lo = max(0, i - window + 1)
        hist = [v for v in vals[lo:i + 1] if v is not None]
        if len(hist) < min_obs:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)

    return f


def run_variant(gate, start, end):
    b = bt.Backtest(start, end, rule="to-expiry", exit_before=6,
                    min_credit_ratio=0.30, fee=FEE, gate=gate)
    rounds, _ = b.run()
    if not rounds:
        return None
    # 单组净收益(元/价差)
    per = [r["pnl_yuan"] for r in rounds]
    wins = sum(1 for p in per if p > 0)
    # 资金模拟
    rows, eq, final = simulate(rounds, initial=INITIAL, margin=MARGIN, frac=FRAC, max_lots=MAX_LOTS)
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    years = (bt.dt.date.fromisoformat(rounds[-1]["exit_date"]) -
             bt.dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
    cagr = (final / INITIAL) ** (1 / years) - 1 if years > 0 and final > 0 else None
    return {
        "rounds": len(rounds), "sum_pnl": sum(per), "avg_pnl": sum(per) / len(per),
        "win_rate": wins / len(per), "avg_credit": sum(r["credit_yuan"] for r in rounds) / len(rounds),
        "final": final, "cagr": cagr, "max_dd": dd, "max_dd_pct": ddp,
        "years": round(years, 2),
        "first": rounds[0]["entry_date"], "last": rounds[-1]["entry_date"],
    }


def main():
    pe, iv = load_series()
    pe_pct = make_pct(pe, 1, 60, 24)      # 滚动 5 年(月频)
    pb_pct = make_pct(pe, 2, 60, 24)
    iv_pct = make_pct(iv, 1, 750, 120)    # 滚动 3 年(日频)

    def g_pe(x):   return (pe_pct(x) or 0.5) < 0.5
    def g_pe4(x):  return (pe_pct(x) or 0.5) < 0.4
    def g_pb(x):   return (pb_pct(x) or 0.5) < 0.5
    def g_iv(x):   return (iv_pct(x) or 0.5) > 0.5
    def g_iv7(x):  return (iv_pct(x) or 0.5) > 0.7
    def g_and(x):  return g_pe(x) and g_iv(x)
    def g_or(x):   return g_pe(x) or g_iv(x)

    variants = [
        ("基线 V2+", None),
        ("PE 分位 < 50%", g_pe),
        ("PE 分位 < 40%", g_pe4),
        ("PB 分位 < 50%", g_pb),
        ("IV 分位 > 50%", g_iv),
        ("IV 分位 > 70%", g_iv7),
        ("PE<50 且 IV>50", g_and),
        ("PE<50 或 IV>50", g_or),
    ]
    out = {"full": {}, "oos": {}}
    for tag, (name, gate) in (("full", None),) * 0:
        pass
    for name, gate in variants:
        a = run_variant(gate, START, END)
        b = run_variant(gate, OOS_START, END)
        out["full"][name] = a
        out["oos"][name] = b
        print("%-14s 全期: 轮数%3d 单组累计%8.0f 年化%6.1f%% 回撤%5.1f%% 期末%9.0f | OOS: 轮数%3d 单组%7.0f 年化%6.1f%% 回撤%5.1f%%"
              % (name, a["rounds"], a["sum_pnl"], (a["cagr"] or 0) * 100, a["max_dd_pct"] * 100,
                 a["final"], b["rounds"], b["sum_pnl"], (b["cagr"] or 0) * 100, b["max_dd_pct"] * 100))
    json.dump(out, open(os.path.join(OUT, "v2p_opt.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
