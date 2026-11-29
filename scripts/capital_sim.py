# -*- coding: utf-8 -*-
"""Capital-constrained simulation.

Rules
-----
* initial capital 3,000 CNY;
* each spread (1 short ATM put + 1 long put) occupies a fixed 1,000 CNY margin;
* at each entry: lots = floor(50% * capital / 1000);
* PnL = lots * (round PnL per spread); compounding, no fees/slippage.
"""
import csv
import json
import os

import backtest as bt

START, END = "2015-03-02", "2026-11-27"
INITIAL, MARGIN, FRAC = 3000.0, 1000.0, 0.5


def simulate(rounds, initial=INITIAL, margin=MARGIN, frac=FRAC, fixed_lots=None, max_lots=None):
    cap = initial
    rows, equity = [], []
    for r in rounds:
        lots = fixed_lots if fixed_lots is not None else int((frac * cap) // margin)
        if max_lots is not None and lots > max_lots:
            lots = max_lots
        if lots < 1:
            rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": 0,
                         "cap_before": round(cap, 2), "margin": 0, "pnl": 0.0,
                         "cap_after": round(cap, 2), "ret": 0.0, "skipped": True})
            continue
        for d, cum in r["_daily"]:
            equity.append([d, round(cap + lots * cum, 2)])
        cap_after = cap + lots * r["pnl_yuan"]
        rows.append({"entry": r["entry_date"], "exit": r["exit_date"], "lots": lots,
                     "cap_before": round(cap, 2), "margin": round(lots * margin, 2),
                     "pnl": round(lots * r["pnl_yuan"], 2),
                     "cap_after": round(cap_after, 2),
                     "ret": round(lots * r["pnl_yuan"] / cap, 6), "skipped": False})
        cap = cap_after
    return rows, equity, cap


def fill_equity(equity, calendar, initial=INITIAL):
    """把持仓日之间的空档填成前值, 得到完整资金曲线."""
    m = dict(equity)
    out, last = [], initial
    for d in calendar:
        if d < START:
            continue
        if d in m:
            last = m[d]
        out.append([d, round(last, 2)])
    return out


def stats(rows, eq, final, initial=INITIAL):
    peak, peak_d, dd, dd_pct = initial, None, 0.0, 0.0
    dd_at = dd_pct_at = dd_peak_at = dd_pct_peak_at = None
    cur_peak, cur_peak_d = initial, None
    for d, v in eq:
        if v > cur_peak:
            cur_peak, cur_peak_d = v, d
        if cur_peak - v > dd:
            dd, dd_at, dd_peak_at = cur_peak - v, d, cur_peak_d
        if cur_peak > 0 and (cur_peak - v) / cur_peak > dd_pct:
            dd_pct, dd_pct_at, dd_pct_peak_at = (cur_peak - v) / cur_peak, d, cur_peak_d
    lots = [r["lots"] for r in rows if not r["skipped"]]
    return {
        "initial": initial, "final": round(final, 2),
        "total_return": round(final / initial - 1, 4),
        "cagr": round((final / initial) ** (1 / 11.74) - 1, 4),
        "max_dd": round(dd, 2), "max_dd_pct": round(dd_pct, 4),
        "dd_at": dd_at, "dd_peak_at": dd_peak_at,
        "dd_pct_at": dd_pct_at, "dd_pct_peak_at": dd_pct_peak_at,
        "min_equity": round(min(v for _, v in eq), 2),
        "rounds": len(rows), "traded": len(lots),
        "skipped": sum(1 for r in rows if r["skipped"]),
        "wins": sum(1 for r in rows if r["pnl"] > 0),
        "losses": sum(1 for r in rows if r["pnl"] < 0),
        "lots_avg": round(sum(lots) / len(lots), 2) if lots else 0,
        "lots_max": max(lots) if lots else 0,
        "lots_last": lots[-1] if lots else 0,
        "max_loss_round": round(min(r["pnl"] for r in rows), 2),
        "max_win_round": round(max(r["pnl"] for r in rows), 2),
    }


def yearly(rows, eq, initial):
    out = {}
    prev_cap = initial
    for y in sorted({r["entry"][:4] for r in rows}):
        ys = [v for d, v in eq if d.startswith(y)]
        cap_end = ys[-1] if ys else prev_cap
        yrows = [r for r in rows if r["entry"][:4] == y]
        lots = [r["lots"] for r in yrows if not r["skipped"]]
        out[y] = {"cap_end": round(cap_end, 2), "ret": round(cap_end / prev_cap - 1, 4),
                  "rounds": len(yrows), "lots_avg": round(sum(lots) / len(lots), 1) if lots else 0,
                  "lots_max": max(lots) if lots else 0}
        prev_cap = cap_end
    return out


def main():
    cal = bt.load_db()[1]
    variants = [
        ("v2", dict(rule="to-expiry", exit_before=6), {}),
        ("v2p", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30), {}),
        # 敏感性
        ("v2_fee2", dict(rule="to-expiry", exit_before=6, fee=2), {}),
        ("v2_full", dict(rule="to-expiry", exit_before=6), dict(frac=1.0)),
        ("v2_fixed", dict(rule="to-expiry", exit_before=6), dict(fixed_lots=1)),
        ("v2_fixed_fee2", dict(rule="to-expiry", exit_before=6, fee=2), dict(fixed_lots=1)),
    ]
    payload = {"variants": {}, "meta": {"initial": INITIAL, "margin": MARGIN, "frac": FRAC,
                                        "start": START, "end": END}}
    for key, kw, extra in variants:
        b = bt.Backtest(START, END, **kw)
        rounds, _ = b.run()
        rows, eq, final = simulate(rounds, **extra)
        ev = fill_equity(eq, cal)
        s = stats(rows, ev, final)
        s["name"] = key
        s["yearly"] = yearly(rows, ev, INITIAL)
        payload["variants"][key] = {"stats": s, "rows": rows, "equity": ev}
        print("%-8s final=%9.0f ret=%7.1f%% cagr=%5.1f%% dd=%8.0f (%4.1f%%) lots_avg=%.2f max=%d"
              % (key, s["final"], s["total_return"] * 100, s["cagr"] * 100,
                 s["max_dd"], s["max_dd_pct"] * 100, s["lots_avg"], s["lots_max"]))

    with open(os.path.join("..", "output", "capital_sim.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    # 逐轮 CSV (V2)
    with open(os.path.join("..", "output", "bt_v2_capital_rounds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(payload["variants"]["v2"]["rows"][0].keys()))
        w.writeheader()
        w.writerows(payload["variants"]["v2"]["rows"])


if __name__ == "__main__":
    main()
