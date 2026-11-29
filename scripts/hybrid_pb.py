# -*- coding: utf-8 -*-
"""混合策略的 PB 台阶加仓版: PB<1.10→50%, <1.05→60%, <1.00→70%, <0.95→80%."""
import bisect
import datetime as dt
import json
import os

import hybrid as H

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
RUNGS = [(1.10, 0.50), (1.05, 0.60), (1.00, 0.70), (0.95, 0.80)]


def frac_for(pbv):
    f = 0.0
    for th, fr in RUNGS:
        if pbv < th:
            f = fr
    return f


def main():
    etf, by_exp, px, pb = H.load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= H.START]
    me_td = []
    for d in pdates:
        i = bisect.bisect_right(cal, d) - 1
        me_td.append(cal[i] if i >= 0 else None)

    def pb_monthly(d):
        i = bisect.bisect_right(pdates, d) - 1
        return pvals[i] if i >= 0 else None

    def pb_est(d):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or me_td[i] is None:
            return None
        return pvals[i] * etf[d] / etf[me_td[i]]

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
                j = idx[e] - H.EXIT_BEFORE
                if j > idx[day]:
                    return e, cal[j]
            elif cal[-1] > day:
                return e, cal[-1]
        return None, None

    cap = H.INITIAL
    eq, trades, rounds = [], [], []
    day_i = idx[H.START]
    guard = 0
    while day_i < len(cal) - 1 and guard < 5000:
        guard += 1
        d = cal[day_i]
        pbv = pb_monthly(d)
        deep_frac = frac_for(pbv) if pbv is not None else 0.0
        normal = deep_frac == 0 and (pct_at(d) or 1) < 0.6
        if deep_frac == 0 and not normal:
            nxt = next((e for e in expiries if e > d), None)
            if nxt is None:
                break
            day_i = idx_of(nxt)
            continue
        frac = deep_frac if deep_frac > 0 else 0.5
        exp, exit_date = find_expiry(d)
        if exp is None:
            break
        got = H.pick_spread(by_exp, exp, d, etf[d])
        if not got:
            day_i = idx_of(exp); continue
        c1, c2, k1, k2 = got
        c1["_k"], c2["_k"] = k1, k2
        p1, p2 = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
        if p1 is None or p2 is None:
            day_i = idx_of(exp); continue
        u1, u2 = H.unit_on(c1, d), H.unit_on(c2, d)
        credit = p1 * u1 - p2 * u2
        if credit < H.MIN_CREDIT * (k1 - k2) * u1:
            day_i = idx_of(exp); continue
        lots = int(frac * cap // H.MARGIN)
        if lots < 1:
            day_i = idx_of(exp); continue
        tr = [{"date": d, "lots": lots, "c1": c1, "c2": c2, "credit": credit}]
        adds = 0
        # 持有期内按日频估算 PB 触发下一档
        cur_frac = frac
        for j in range(day_i + 1, idx[exit_date]):
            dd = cal[j]
            pe = pb_est(dd)
            if pe is None:
                continue
            f2 = frac_for(pe)
            if f2 <= cur_frac:
                continue
            want = max(int(f2 * cap // H.MARGIN), int(cur_frac * cap // H.MARGIN) + 1)
            add = want - sum(t["lots"] for t in tr)
            if add <= 0:
                continue
            g2 = H.pick_spread(by_exp, exp, dd, etf[dd])
            if not g2:
                continue
            n1, n2, nk1, nk2 = g2
            n1["_k"], n2["_k"] = nk1, nk2
            q1, q2 = px.get((n1["security_id"], dd)), px.get((n2["security_id"], dd))
            if q1 is None or q2 is None:
                continue
            nu1, nu2 = H.unit_on(n1, dd), H.unit_on(n2, dd)
            nc = q1 * nu1 - q2 * nu2
            if nc < H.MIN_CREDIT * (nk1 - nk2) * nu1:
                continue
            tr.append({"date": dd, "lots": add, "c1": n1, "c2": n2, "credit": nc})
            cur_frac = f2
            adds += 1
        pnl = 0.0
        for t in tr:
            q1 = px.get((t["c1"]["security_id"], exit_date))
            q2 = px.get((t["c2"]["security_id"], exit_date))
            if q1 is None or q2 is None:
                q1, q2 = px.get((t["c1"]["security_id"], t["date"])), px.get((t["c2"]["security_id"], t["date"]))
            u1x, u2x = H.unit_on(t["c1"], exit_date), H.unit_on(t["c2"], exit_date)
            cost = q1 * u1x - q2 * u2x
            tp = (t["credit"] - cost - H.FEE * 4) * t["lots"]
            pnl += tp
            trades.append({"开仓日": t["date"], "平仓日": exit_date,
                           "卖腿代码": t["c1"]["contract_id"], "卖腿名称": t["c1"]["symbol"],
                           "买腿代码": t["c2"]["contract_id"], "买腿名称": t["c2"]["symbol"],
                           "行权价": t["c1"]["_k"], "低腿": t["c2"]["_k"], "组数": t["lots"],
                           "权利金": round(t["credit"] * t["lots"], 2),
                           "平仓成本": round(cost * t["lots"], 2),
                           "手续费": round(H.FEE * 4 * t["lots"], 2),
                           "盈亏": round(tp, 2), "模式": "深价值" if deep_frac else "分位"})
        for j in range(day_i + 1, idx[exit_date] + 1):
            dd = cal[j]
            unreal = 0.0
            for t in tr:
                a = px.get((t["c1"]["security_id"], dd)); b = px.get((t["c2"]["security_id"], dd))
                if a is None or b is None:
                    continue
                val = a * H.unit_on(t["c1"], dd) - b * H.unit_on(t["c2"], dd)
                unreal += (t["credit"] - val) * t["lots"]
            eq.append([dd, cap + unreal])
        rounds.append({"entry": d, "exit": exit_date, "mode": "深价值" if deep_frac else "分位",
                       "lots": sum(t["lots"] for t in tr), "tranches": len(tr), "adds": adds,
                       "pnl": round(pnl, 2), "cap": round(cap + pnl, 2)})
        cap += pnl
        day_i = idx_of(exp)

    peak, dd, ddp = H.INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    print("PB台阶  轮数 %d 笔数 %d 期末 %.0f 年化 %.1f%% 回撤 %.1f%% (%0.f) 加仓轮 %d" %
          (len(rounds), len(trades), cap, ((cap / H.INITIAL) ** (1 / 11.74) - 1) * 100,
           ddp * 100, dd, sum(1 for r in rounds if r["adds"] > 0)))
    for r in rounds:
        if r["adds"]:
            print("   ", r["entry"], "tranches", r["tranches"], "pnl", r["pnl"])
    json.dump({"rounds": rounds, "trades": trades, "final": cap,
               "cagr_full": (cap / H.INITIAL) ** (1 / 11.74) - 1, "dd": dd, "ddp": ddp,
               "equity": eq},
              open(os.path.join(OUT, "hybrid_PB台阶.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
