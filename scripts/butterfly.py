# -*- coding: utf-8 -*-
"""Iron butterfly (铁蝶式) backtest.

一组 = 卖 1 张 ATM PUT + 买 1 张 ATM-0.1 PUT + 卖 1 张 ATM CALL + 买 1 张 ATM+0.1 CALL
保证金 2,000 元/组；每轮开最近到期的合约，到期前 6 个交易日平仓，随即开下一个月的合约。
"""
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")

INITIAL, MARGIN, FEE = 300000.0, 2000.0, 2.5
EXIT_BEFORE = 6
WING = 0.1
FRACS = [0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80]


def load():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    px = {}
    for sid, d, c in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
        px[(sid, d)] = c
    con.close()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    return etf, by_exp, px


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def unit_on(c, d):
    if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
        return 10000.0
    return 10000.0 if d < c["adjust_date"] else 10000.0 * (c["strike"] / c["strike_after_adjust"])


def pick(by_exp, exp, d, S):
    puts, calls = {}, {}
    for c in by_exp.get(exp, []):
        if c["list_date"] > d or c["expiry_date"] < d:
            continue
        k = round(strike_on(c, d), 4)
        (puts if c["side"] == "P" else calls).setdefault(k, []).append(c)
    if not puts or not calls:
        return None
    K = min(puts, key=lambda k: abs(k - S))
    if K not in calls:
        return None
    lower = [k for k in puts if k < K - 1e-9]
    higher = [k for k in calls if k > K + 1e-9]
    if not lower or not higher:
        return None
    kl = min(lower, key=lambda k: abs(k - (K - WING)))
    kh = min(higher, key=lambda k: abs(k - (K + WING)))
    return K, kl, kh, puts[K][0], puts[kl][0], calls[K][0], calls[kh][0]


def legs_value(px, d, legs, units):
    vals = []
    for c, u in zip(legs, units):
        v = px.get((c["security_id"], d))
        if v is None:
            return None
        vals.append(v * u)
    # 卖put - 买put + 卖call - 买call
    return (vals[0] - vals[1]) + (vals[2] - vals[3])


def run(etf, by_exp, px, frac, exit_before=EXIT_BEFORE):
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e in idx]
    start = "2015-03-02"
    start_i = next(i for i, d in enumerate(cal) if d >= start)
    entry = cal[start_i]

    cap = INITIAL
    rows, equity = [], []
    peak, max_dd = INITIAL, 0.0
    epos = next(i for i, e in enumerate(expiries) if e > start)

    while epos < len(expiries):
        exp = expiries[epos]
        exit_i = idx[exp] - exit_before
        if exit_i <= idx.get(entry, start_i):
            epos += 1
            continue
        exit_date = cal[exit_i]
        S = etf[entry]
        lots = int(frac * cap // MARGIN)
        if lots < 1:
            rows.append({"entry": entry, "exit": exit_date, "expiry": exp, "lots": 0,
                         "skipped": True, "pnl": 0.0, "cap_start": round(cap, 2),
                         "cap_end": round(cap, 2), "K": None, "credit": 0.0})
            entry = exit_date
            epos += 1
            continue
        picked = pick(by_exp, exp, entry, S)
        if not picked:
            entry = exit_date
            epos += 1
            continue
        K, kl, kh, sp, lp, sc, lc = picked
        legs = (sp, lp, sc, lc)
        units = [unit_on(x, entry) for x in legs]
        credit = legs_value(px, entry, legs, units)
        if credit is None:
            entry = exit_date
            epos += 1
            continue
        credit *= lots
        fee_open = FEE * 4 * lots
        cap -= fee_open

        for i in range(idx[entry] + 1, idx[exit_date] + 1):
            d = cal[i]
            u = [unit_on(x, d) for x in legs]
            val = legs_value(px, d, legs, u)
            if val is None:
                continue
            eq = cap + (credit - val * lots)
            equity.append([d, round(eq, 2)])
            peak = max(peak, eq)
            max_dd = max(max_dd, peak - eq)
            if d == exit_date:
                if exit_before == 0:
                    intrinsic = min(WING, abs(etf[d] - K))
                    cost = intrinsic * 10000 * lots
                else:
                    cost = val * lots
                fee_close = FEE * 4 * lots
                pnl = credit - cost - fee_close          # 开仓费已在入场时扣除
                cap_start = cap + fee_open
                cap += pnl
                rows.append({"entry": entry, "exit": exit_date, "expiry": exp, "lots": lots,
                             "skipped": False, "K": K, "credit": round(credit, 2),
                             "cost": round(cost, 2), "fee": round(fee_open + fee_close, 2),
                             "pnl": round(pnl - fee_open, 2), "cap_start": round(cap_start, 2),
                             "cap_end": round(cap, 2),
                             "ret": round((pnl - fee_open) / cap_start, 6) if cap_start else 0,
                             "S": S, "S_exit": etf[d]})
        entry = exit_date
        epos += 1

    ms = [r for r in rows if not r["skipped"]]
    wins = [r["pnl"] for r in ms if r["pnl"] > 0]
    losses = [r["pnl"] for r in ms if r["pnl"] < 0]
    return {"frac": frac, "final": cap, "rows": rows, "equity": equity, "max_dd": max_dd,
            "rounds": len(ms), "win_rate": len(wins) / len(ms) if ms else None,
            "avg_credit": sum(r["credit"] for r in ms) / len(ms) if ms else None,
            "avg_win": sum(wins) / len(wins) if wins else 0,
            "avg_loss": sum(losses) / len(losses) if losses else 0,
            "worst": min((r["pnl"] for r in ms), default=0),
            "best": max((r["pnl"] for r in ms), default=0),
            "max_lots": max((r["lots"] for r in ms), default=0)}


def main():
    etf, by_exp, px = load()
    out = {}
    # 先看平仓时点的影响
    print("平仓时点对比 (保证金 30%):")
    for eb in (0, 2, 4, 6):
        rr = run(etf, by_exp, px, 0.30, exit_before=eb)
        cagr = (rr["final"] / INITIAL) ** (1 / 11.74) - 1
        eq = rr["equity"]; peak = 0; ddp = 0
        for _, v in eq:
            peak = max(peak, v)
            if peak > 0: ddp = max(ddp, (peak - v) / peak)
        out["eb%d_30" % eb] = rr
        print("  到期前 %d 天平仓: final=%9.0f cagr=%5.1f%% dd=%4.1f%%" % (eb, rr["final"], cagr * 100, ddp * 100))
    print()
    for f in FRACS:
        r = run(etf, by_exp, px, f)
        out["%02d" % int(f * 100)] = r
        eq = r["equity"]
        peak, ddp = 0, 0
        for _, v in eq:
            peak = max(peak, v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        cagr = (r["final"] / INITIAL) ** (1 / 11.74) - 1
        print("frac=%2d%% final=%10.0f cagr=%5.1f%% dd=%9.0f (%4.1f%%) 轮数=%d 胜率=%4.1f%% 均权利金=%6.0f 最大手数=%d"
              % (f * 100, r["final"], cagr * 100, r["max_dd"], ddp * 100, r["rounds"],
                 (r["win_rate"] or 0) * 100, r["avg_credit"] or 0, r["max_lots"]))
    json.dump({"runs": out, "initial": INITIAL, "margin": MARGIN, "fee": FEE,
               "exit_before": EXIT_BEFORE, "wing": WING},
              open(os.path.join(OUT, "butterfly.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
