# -*- coding: utf-8 -*-
"""plan_pb60 连续持仓版: 平仓当日立即尝试开下一个合约, 闸门不变."""
import bisect
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC = 300000.0, 1000.0, 2.5, 0.50
START, END = "2015-03-02", "2026-11-27"
EXIT_BEFORE, WIDTH, MIN_CREDIT = 6, 0.1, 0.30


def load():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    px = {}
    for sid, d, c in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
        px[(sid, d)] = c
    pb = [(r["trade_date"], r["pb"]) for r in
          con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    return etf, by_exp, px, pb


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def unit_on(c, d):
    if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
        return 10000.0
    return 10000.0 if d < c["adjust_date"] else 10000.0 * (c["strike"] / c["strike_after_adjust"])


def pick(by_exp, exp, d, S, width=None):
    """width: 买入腿与 ATM 的价差(元), 默认 WIDTH(=0.1)"""
    if width is None:
        width = WIDTH
    cands = []
    for c in by_exp.get(exp, []):
        if c["side"] != "P" or c["list_date"] > d or c["expiry_date"] < d:
            continue
        cands.append((c, strike_on(c, d)))
    if len(cands) < 2:
        return None
    cands.sort(key=lambda x: x[1])
    c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
    lowers = [x for x in cands if x[1] < k1 - 1e-9]
    if not lowers:
        return None
    c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - width)))
    return c1, c2, k1, k2


def main():
    etf, by_exp, px, pb = load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= START]

    def pct(d, w=60, mo=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    def idx_of(e):
        return idx[e] if e in idx else len(cal) - 1

    def try_open(day):
        """找最近的可交易到期月, 检查闸门, 返回 (exp, exit_date, got) 或 None"""
        S = etf[day]
        for e in expiries:
            if e in idx:
                j = idx[e] - EXIT_BEFORE
                if j <= idx[day]:
                    continue
                exit_date = cal[j]
            else:
                if cal[-1] <= day:
                    continue
                exit_date = cal[-1]
            p = pct(day)
            if p is None or p >= 0.60:
                return None
            got = pick(by_exp, e, day, S)
            if not got:
                return None
            c1, c2, k1, k2 = got
            p1, p2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            if p1 is None or p2 is None:
                return None
            u1, u2 = unit_on(c1, day), unit_on(c2, day)
            credit = p1 * u1 - p2 * u2
            width = abs(k1 - k2) * u1
            if width <= 0 or credit < MIN_CREDIT * width:
                return None
            return e, exit_date, (c1, c2, k1, k2, credit, credit / width)
        return None

    def run(mode):
        cap = INITIAL
        eq, trades, rounds = [], [], []
        day = cal[idx[START]]
        guard = 0
        while guard < 5000:
            guard += 1
            if day not in idx or idx[day] >= len(cal) - 1:
                break
            r = try_open(day)
            if not r:
                # 闸门不通过: 跳到下一个到期日(基准节奏)
                nxt = next((x for x in expiries if x in idx and x > day), None)
                if nxt is None:
                    break
                day = cal[idx[nxt]]
                continue
            e, exit_date, (c1, c2, k1, k2, credit, ratio) = r
            lots = int(FRAC * cap // MARGIN)
            if lots < 1:
                break
            q1 = px.get((c1["security_id"], exit_date))
            q2 = px.get((c2["security_id"], exit_date))
            if q1 is None or q2 is None:
                q1, q2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            u1x, u2x = unit_on(c1, exit_date), unit_on(c2, exit_date)
            cost = q1 * u1x - q2 * u2x
            pnl_per = credit - cost - FEE * 4
            pnl = lots * pnl_per
            trades.append({"开仓日": day, "平仓日": exit_date,
                           "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                           "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                           "行权价": round(k1, 3), "低腿": round(k2, 3), "组数": lots,
                           "权利金/宽度": round(ratio, 4), "盈亏": round(pnl, 2),
                           "开仓资金": round(cap, 2), "到期月": e})
            for j in range(idx[day] + 1, idx[exit_date] + 1):
                d = cal[j]
                a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                if a is None or b is None:
                    continue
                val = a * unit_on(c1, d) - b * unit_on(c2, d)
                eq.append([d, cap + lots * (credit - val)])
            rounds.append({"entry": day, "exit": exit_date, "lots": lots, "pnl": round(pnl, 2),
                           "cap": round(cap + pnl, 2), "ratio": round(ratio, 4)})
            cap += pnl
            if mode == "continuous":
                day = exit_date          # 平仓当日立即再试
            else:
                nxt = next((x for x in expiries if x in idx and x >= exit_date), None)
                day = cal[idx[nxt]] if nxt else None
                if day is None:
                    break
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        return {"final": cap, "cagr": (cap / INITIAL) ** (1 / 11.74) - 1, "dd": dd, "ddp": ddp,
                "rounds": len(rounds), "trades": trades, "detail": rounds, "equity": eq}

    out = {}
    for mode in ("base", "continuous"):
        s = run(mode)
        out[mode] = s
        print("%-10s 轮数 %d 期末 %10.0f 年化 %5.1f%% 回撤 %5.1f%% (%.0f)" %
              (mode, s["rounds"], s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk not in ("equity",)} for k, v in out.items()},
              open(os.path.join(OUT, "continuous.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "continuous_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
