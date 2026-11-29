# -*- coding: utf-8 -*-
"""V2+ 估值过滤：阈值扫描 + 按 PE 分位动态调仓位."""
import json
import os

import backtest as bt
import optimize_v2p as opt
from optimize_v2p import (DB, END, INITIAL, MARGIN, FEE, FRAC, MAX_LOTS, START, make_pct, load_series)

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def sim_dynamic(rounds, frac_fn):
    cap = INITIAL
    rows, equity = [], []
    for r in rounds:
        f = frac_fn(r["entry_date"])
        lots = min(int(f * cap // MARGIN), MAX_LOTS)
        if lots < 1:
            rows.append({"entry": r["entry_date"], "lots": 0, "pnl": 0.0,
                         "cap_before": cap, "frac": f, "skipped": True})
            continue
        for d, cum in r["_daily"]:
            equity.append([d, cap + lots * cum])
        pnl = lots * r["pnl_yuan"]
        rows.append({"entry": r["entry_date"], "lots": lots, "pnl": pnl,
                     "cap_before": cap, "cap_after": cap + pnl, "frac": f, "skipped": False})
        cap += pnl
    peak, dd, ddp = INITIAL, 0.0, 0.0
    for _, v in equity:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    return cap, dd, ddp, rows


def main():
    pe, iv = load_series()
    pe_pct = make_pct(pe, 1, 60, 24)
    iv_pct = make_pct(iv, 1, 750, 120)

    print("PE 阈值扫描 (全期 2015-2026, 资金 30 万 / 30% 上限):")
    res = {}
    for th in (0.30, 0.40, 0.50, 0.60, 0.70):
        gate = lambda d, th=th: (pe_pct(d) if pe_pct(d) is not None else 0.5) < th
        b = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30,
                        fee=FEE, gate=gate)
        rounds, _ = b.run()
        per = [r["pnl_yuan"] for r in rounds]
        rows, eq, final = bt.bt_capital_sim(rounds) if hasattr(bt, "bt_capital_sim") else (None, None, None)
        cap, dd, ddp, srows = sim_dynamic(rounds, lambda d: FRAC)
        yrs = (bt.dt.date.fromisoformat(rounds[-1]["exit_date"]) - bt.dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
        cagr = (cap / INITIAL) ** (1 / yrs) - 1
        res["pe%.2f" % th] = {"rounds": len(rounds), "sum": sum(per), "avg": sum(per) / len(per),
                              "final": cap, "cagr": cagr, "dd": dd, "ddp": ddp, "years": yrs}
        print("  PE<%d%%: 轮数%3d 平均%6.0f 年化%6.1f%% 回撤%5.1f%% 期末%9.0f"
              % (th * 100, len(rounds), sum(per) / len(per), cagr * 100, ddp * 100, cap))

    print()
    print("按 PE 分位动态调仓位 (便宜多卖、贵少卖/不卖):")
    def frac_fn(d):
        p = pe_pct(d)
        if p is None:
            return 0.15
        if p < 0.30:
            return 0.40
        if p < 0.50:
            return 0.30
        if p < 0.70:
            return 0.15
        return 0.0
    b = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE)
    rounds, _ = b.run()
    cap, dd, ddp, srows = sim_dynamic(rounds, frac_fn)
    yrs = (bt.dt.date.fromisoformat(rounds[-1]["exit_date"]) - bt.dt.date.fromisoformat(rounds[0]["entry_date"])).days / 365.25
    cagr = (cap / INITIAL) ** (1 / yrs) - 1
    print("  动态仓位: 轮数%3d 年化%6.1f%% 回撤%5.1f%% 期末%9.0f  (实际交易 %d 轮)"
          % (len(rounds), cagr * 100, ddp * 100, cap, sum(1 for r in srows if not r["skipped"])))
    res["dynamic"] = {"rounds": len(rounds), "final": cap, "cagr": cagr, "dd": dd, "ddp": ddp,
                      "traded": sum(1 for r in srows if not r["skipped"])}

    # 同一动态仓位下的 OOS
    b2 = bt.Backtest("2022-01-01", END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE)
    r2, _ = b2.run()
    cap2, dd2, ddp2, sr2 = sim_dynamic(r2, frac_fn)
    yrs2 = (bt.dt.date.fromisoformat(r2[-1]["exit_date"]) - bt.dt.date.fromisoformat(r2[0]["entry_date"])).days / 365.25
    print("  动态仓位 OOS(2022+): 轮数%3d 年化%6.1f%% 回撤%5.1f%% 期末%9.0f"
          % (len(r2), ((cap2 / INITIAL) ** (1 / yrs2) - 1) * 100, ddp2 * 100, cap2))
    res["dynamic_oos"] = {"rounds": len(r2), "final": cap2, "ddp": ddp2,
                          "cagr": (cap2 / INITIAL) ** (1 / yrs2) - 1}

    json.dump(res, open(os.path.join(OUT, "v2p_opt2.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
