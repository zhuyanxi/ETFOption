# -*- coding: utf-8 -*-
"""混合策略: PB<1.1 深价值档(50% 起, 越跌加到 80%) + 其余用分位 60% 闸门."""
import bisect
import datetime as dt
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE = 300000.0, 1000.0, 2.5
START, END = "2015-03-02", "2026-11-27"
EXIT_BEFORE, WIDTH, MIN_CREDIT = 6, 0.1, 0.30
BASE_FRAC = 0.50
DEEP_PB, DEEP_FRAC = 1.1, 0.50
ADD_STEPS = [(0.03, 0.60), (0.06, 0.70), (0.09, 0.80)]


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


def pick_spread(by_exp, exp, d, S):
    cands = []
    for c in by_exp.get(exp, []):
        if c["side"] != "P" or c["list_date"] > d or c["expiry_date"] < d:
            continue
        cands.append((c, strike_on(c, d)))
    if len(cands) < 2:
        return None
    cands.sort(key=lambda x: x[1])     # 与引擎一致: 平价并列取低行权价
    c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
    lowers = [x for x in cands if x[1] < k1 - 1e-9]
    if not lowers:
        return None
    c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - WIDTH)))
    return c1, c2, k1, k2


def leg_prices(px, c1, c2, d):
    p1, p2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
    if p1 is None or p2 is None:
        return None
    u1, u2 = unit_on(c1, d), unit_on(c2, d)
    return p1 * u1 - p2 * u2, abs(c1["_k"] - c2["_k"]) * u1


def main():
    etf, by_exp, px, pb = load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= START]

    def pb_at(d):
        i = bisect.bisect_right(pdates, d) - 1
        return pvals[i] if i >= 0 else None

    def pct_at(d, w=60, mo=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    def idx_of(e):
        return idx[e] if e in idx else len(cal) - 1

    def find_expiry(day):
        for e in expiries:
            if e <= day:
                continue
            if e in idx:
                j = idx[e] - EXIT_BEFORE
                if j > idx[day]:
                    return e, cal[j]
            elif cal[-1] > day:
                return e, cal[-1]
        return None, None

    # 只有 2025 之后的数据才有 PB<1.1 的机会, 先看分布
    deep_days = sum(1 for d in cal if (pb_at(d) or 9) < DEEP_PB)
    print("PB<1.1 的交易日: %d / %d" % (deep_days, len(cal)))

    for variant, allow_add, steps in (("无加仓", False, ADD_STEPS),
                                     ("加仓3/6/9%", True, [(0.03, 0.6), (0.06, 0.7), (0.09, 0.8)]),
                                     ("加仓0.5/1/1.5%", True, [(0.005, 0.6), (0.01, 0.7), (0.015, 0.8)])):
        cap = INITIAL
        equity, trades, rounds = [], [], []
        day_i = idx[START]
        guard = 0
        while day_i < len(cal) - 1 and guard < 5000:
            guard += 1
            d = cal[day_i]
            pbv = pb_at(d)
            pct = pct_at(d)
            deep = pbv is not None and pbv < DEEP_PB
            normal = (pct is not None and pct < 0.6)
            if not deep and not normal:
                # 跳到下一个到期日
                nxt = next((e for e in expiries if e > d), None)
                if nxt is None:
                    break
                day_i = idx[nxt] if nxt in idx else len(cal) - 1
                continue
            exp, exit_date = find_expiry(d)
            if exp is None:
                break
            got = pick_spread(by_exp, exp, d, etf[d])
            if not got:
                day_i = idx_of(exp)
                continue
            c1, c2, k1, k2 = got
            c1["_k"], c2["_k"] = k1, k2
            p1, p2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
            if p1 is None or p2 is None:
                day_i = idx_of(exp)
                continue
            u1, u2 = unit_on(c1, d), unit_on(c2, d)
            credit = p1 * u1 - p2 * u2
            if credit < MIN_CREDIT * (k1 - k2) * u1:
                day_i = idx_of(exp)
                continue
            lots = int(BASE_FRAC * cap // MARGIN)
            if lots < 1:
                day_i = idx_of(exp)
                continue
            tranches = [{"date": d, "lots": lots, "c1": c1, "c2": c2, "credit": credit,
                         "in": (p1, p2)}]
            if deep and allow_add:
                S0 = etf[d]
                used = 0
                for step, target_frac in steps:
                    for j in range(day_i + 1, idx[exit_date]):
                        dd = cal[j]
                        if dd <= d:
                            continue
                        if etf[dd] > S0 * (1 - step):
                            continue
                        cur_lots = sum(t["lots"] for t in tranches)
                        want = min(int(target_frac * cap // MARGIN), 4000)
                        add = want - cur_lots
                        if add <= 0:
                            break
                        g2 = pick_spread(by_exp, exp, dd, etf[dd])
                        if not g2:
                            break
                        n1, n2, nk1, nk2 = g2
                        n1["_k"], n2["_k"] = nk1, nk2
                        q1, q2 = px.get((n1["security_id"], dd)), px.get((n2["security_id"], dd))
                        if q1 is None or q2 is None:
                            break
                        nu1, nu2 = unit_on(n1, dd), unit_on(n2, dd)
                        ncredit = q1 * nu1 - q2 * nu2
                        if ncredit < MIN_CREDIT * (nk1 - nk2) * nu1:
                            break
                        tranches.append({"date": dd, "lots": add, "c1": n1, "c2": n2,
                                         "credit": ncredit, "in": (q1, q2)})
                        break
            # 平仓
            pnl = 0.0
            for t in tranches:
                q1 = px.get((t["c1"]["security_id"], exit_date))
                q2 = px.get((t["c2"]["security_id"], exit_date))
                if q1 is None or q2 is None:
                    q1, q2 = t["in"]
                u1x, u2x = unit_on(t["c1"], exit_date), unit_on(t["c2"], exit_date)
                cost = q1 * u1x - q2 * u2x
                tp = (t["credit"] - cost - FEE * 4) * t["lots"]
                pnl += tp
                trades.append({"开仓日": t["date"], "平仓日": exit_date,
                               "卖腿代码": t["c1"]["contract_id"], "卖腿名称": t["c1"]["symbol"],
                               "买腿代码": t["c2"]["contract_id"], "买腿名称": t["c2"]["symbol"],
                               "行权价": round(t["c1"]["_k"], 3), "低腿": round(t["c2"]["_k"], 3),
                               "组数": t["lots"], "权利金": round(t["credit"] * t["lots"], 2),
                               "平仓成本": round(cost * t["lots"], 2),
                               "手续费": round(FEE * 4 * t["lots"], 2),
                               "盈亏": round(tp, 2), "模式": "深价值" if deep else "分位"})
            # 逐日盯市
            for j in range(day_i + 1, idx[exit_date] + 1):
                dd = cal[j]
                unreal = 0.0
                for t in tranches:
                    a = px.get((t["c1"]["security_id"], dd))
                    b = px.get((t["c2"]["security_id"], dd))
                    if a is None or b is None:
                        continue
                    val = a * unit_on(t["c1"], dd) - b * unit_on(t["c2"], dd)
                    unreal += (t["credit"] - val) * t["lots"]
                equity.append([dd, cap + unreal])
            rounds.append({"entry": d, "exit": exit_date, "mode": "深价值" if deep else "分位",
                           "lots": sum(t["lots"] for t in tranches), "tranches": len(tranches),
                           "pnl": round(pnl, 2), "cap": round(cap + pnl, 2)})
            cap += pnl
            day_i = idx_of(exp)
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in equity:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        yrs = (dt.date.fromisoformat(rounds[-1]["exit"]) - dt.date.fromisoformat(rounds[0]["entry"])).days / 365.25
        sum_pnl = sum(r["pnl"] for r in rounds)
        print("%-10s 轮数%3d 交易笔%3d 期末%10.0f 年化(全场)%5.1f%% 回撤%5.1f%% (%9.0f)" %
              (variant, len(rounds), len(trades), cap, ((cap / INITIAL) ** (1 / 11.74) - 1) * 100,
               ddp * 100, dd))
        json.dump({"rounds": rounds, "trades": trades, "final": cap,
                   "cagr_full": (cap / INITIAL) ** (1 / 11.74) - 1,
                   "cagr_span": (cap / INITIAL) ** (1 / yrs) - 1,
                   "dd": dd, "ddp": ddp, "equity": equity},
                  open(os.path.join(OUT, "hybrid_%s.json" % variant.replace("/", "_").replace("%", "pct")), "w"),
                  ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
