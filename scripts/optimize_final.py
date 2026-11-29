# -*- coding: utf-8 -*-
"""V2+ 估值/IV 过滤：最终版数据 (供报告使用)."""
import json
import os

import backtest as bt
from optimize_v2p import END, INITIAL, MARGIN, FEE, FRAC, MAX_LOTS, START, make_pct, load_series
from optimize_v2p2 import sim_dynamic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")


def pct_or(x, default=0.5):
    return x if x is not None else default


def run(gate, start=START, end=END, frac=FRAC):
    b = bt.Backtest(start, end, rule="to-expiry", exit_before=6, min_credit_ratio=0.30,
                    fee=FEE, gate=gate)
    rounds, _ = b.run()
    per = [r["pnl_yuan"] for r in rounds]
    cap, dd, ddp, srows = sim_dynamic(rounds, lambda d: frac)
    yrs = (bt.dt.date.fromisoformat(rounds[-1]["exit_date"]) -
           bt.dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
    cagr = (cap / INITIAL) ** (1 / yrs) - 1
    return {"rounds": len(rounds), "sum": round(sum(per)), "avg": round(sum(per) / len(per)),
            "win_rate": sum(1 for p in per if p > 0) / len(per),
            "final": round(cap), "cagr": cagr, "dd": round(dd), "ddp": ddp, "years": round(yrs, 2),
            "first": rounds[0]["entry_date"], "last": rounds[-1]["exit_date"]}, rounds


def main():
    pe, iv = load_series()
    pe_pct = make_pct(pe, 1, 60, 24)
    pb_pct = make_pct(pe, 2, 60, 24)
    iv_pct = make_pct(iv, 1, 750, 120)

    def g_pe(th):
        return lambda d: pct_or(pe_pct(d)) < th

    def g_pb(th):
        return lambda d: pct_or(pb_pct(d)) < th

    def g_iv(th):
        return lambda d: pct_or(iv_pct(d)) > th

    variants = [
        ("基线 V2+", None),
        ("PE 分位 < 30%", g_pe(0.30)),
        ("PE 分位 < 40%", g_pe(0.40)),
        ("PE 分位 < 50%", g_pe(0.50)),
        ("PB 分位 < 50%", g_pb(0.50)),
        ("IV 分位 > 50%", g_iv(0.50)),
        ("PE<50 且 IV>50", lambda d: pct_or(pe_pct(d)) < 0.5 and pct_or(iv_pct(d)) > 0.5),
        ("PE<50 或 IV>50", lambda d: pct_or(pe_pct(d)) < 0.5 or pct_or(iv_pct(d)) > 0.5),
    ]
    out = {"full": {}, "oos": {}}
    eqs = {}
    for name, gate in variants:
        full, rounds = run(gate)
        oos, _ = run(gate, start="2022-01-01")
        out["full"][name] = full
        out["oos"][name] = oos
        _, _, _, srows = sim_dynamic(rounds, lambda d: FRAC)
        # 资金曲线
        cap = INITIAL
        eq = []
        for r, s in zip(rounds, [x for x in srows]):
            if s["skipped"]:
                continue
            for d, cum in r["_daily"]:
                eq.append([d, round(cap + s["lots"] * cum, 2)])
            cap += s["pnl"]
        eqs[name] = eq
        print("%-16s 全期 轮数%3d 均%5.0f 年化%6.1f%% 回撤%5.1f%% 期末%9.0f | OOS 轮数%2d 年化%6.1f%% 回撤%5.1f%%"
              % (name, full["rounds"], full["avg"], full["cagr"] * 100, full["ddp"] * 100,
                 full["final"], oos["rounds"], oos["cagr"] * 100, oos["ddp"] * 100))
    json.dump({"full": out["full"], "oos": out["oos"], "equity": eqs,
               "pe": [[r[0], r[1], r[2]] for r in pe],
               "iv": [[r[0], r[1]] for r in iv]},
              open(os.path.join(OUT, "v2p_opt_final.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
