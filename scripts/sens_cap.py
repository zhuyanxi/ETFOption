# -*- coding: utf-8 -*-
"""参数敏感性: PB分位 x 权利金宽度 x 保证金比例, 共 364 组.
思路: 入场序列只取决于 (PB, 权利金) 两参数 -> 28 次模拟; 保证金只缩放手数 -> 13 次回放.
"""
import bisect
import json
import os

import continuous_entry as C

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
PB_LIST = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]
CR_LIST = [0.25, 0.30, 0.35, 0.40]
FRAC_LIST = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]


def main():
    etf, by_exp, px, pb = C.load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= C.START]
    pct_cache = {}

    def pct(d, w=60, mo=24):
        if d in pct_cache:
            return pct_cache[d]
        i = bisect.bisect_right(pdates, d) - 1
        v = None
        if i >= 0 and pvals[i] is not None:
            hist = [x for x in pvals[max(0, i - w + 1):i + 1] if x is not None]
            if len(hist) >= mo:
                v = sum(1 for x in hist if x < pvals[i]) / len(hist)
        pct_cache[d] = v
        return v

    chain_cache = {}

    def chain(day, e):
        key = (day, e)
        if key in chain_cache:
            return chain_cache[key]
        got = C.pick(by_exp, e, day, etf[day])
        res = None
        if got:
            c1, c2, k1, k2 = got
            p1, p2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            if p1 is not None and p2 is not None:
                u1, u2 = C.unit_on(c1, day), C.unit_on(c2, day)
                credit = p1 * u1 - p2 * u2
                width = abs(k1 - k2) * u1
                if width > 0:
                    res = {"c1": c1, "c2": c2, "k1": k1, "k2": k2, "credit": credit,
                           "ratio": credit / width}
        chain_cache[key] = res
        return res

    def exit_of(e):
        if e in idx:
            j = idx[e] - C.EXIT_BEFORE
            return cal[j] if j > 0 else None
        return cal[-1]

    def simulate(pb_thr, cr_thr):
        """返回该参数下的轮次序列(每轮: 每份/每组的朴素盈亏 + 逐日mtm), 与资金无关."""
        rounds = []
        day = cal[idx[C.START]]
        guard = 0
        while guard < 2000:
            guard += 1
            if day not in idx or idx[day] >= len(cal) - 1:
                break
            p = pct(day)
            opened = False
            if p is not None and p < pb_thr:
                for e in expiries:
                    xd = exit_of(e)
                    if xd is None or xd <= day:
                        continue
                    if idx[xd] <= idx[day]:
                        continue
                    ch = chain(day, e)
                    if not ch or ch["ratio"] < cr_thr:
                        break        # 最近的到期月不满足 -> 当天不开仓(与引擎一致)
                    # 开仓
                    c1, c2 = ch["c1"], ch["c2"]
                    q1 = px.get((c1["security_id"], xd)); q2 = px.get((c2["security_id"], xd))
                    if q1 is None or q2 is None:
                        q1, q2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
                    u1x, u2x = C.unit_on(c1, xd), C.unit_on(c2, xd)
                    cost = q1 * u1x - q2 * u2x
                    per_lot = ch["credit"] - cost - C.FEE * 4
                    mtm = []
                    for j in range(idx[day] + 1, idx[xd] + 1):
                        d = cal[j]
                        a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                        if a is None or b is None:
                            continue
                        val = a * C.unit_on(c1, d) - b * C.unit_on(c2, d)
                        mtm.append([d, ch["credit"] - val])
                    rounds.append({"in": day, "out": xd, "exp": e, "per": round(per_lot, 4),
                                   "ratio": round(ch["ratio"], 4), "k1": round(ch["k1"], 3),
                                   "k2": round(ch["k2"], 3), "mtm": mtm})
                    day = xd
                    opened = True
                    break
            if not opened:
                nxt = next((x for x in expiries if x in idx and x > day), None)
                if nxt is None:
                    break
                day = cal[idx[nxt]]
        return rounds

    MAX_LOTS = 5000

    def replay(rounds, frac):
        cap = C.INITIAL
        eq = []
        maxpeaks = []
        peak = C.INITIAL
        for r in rounds:
            lots = min(int(frac * cap // C.MARGIN), MAX_LOTS)
            if lots < 1:
                break
            for d, m in r["mtm"]:
                v = cap + lots * m
                eq.append([d, v])
                if v > peak:
                    peak = v
            cap += lots * r["per"]
            if cap > peak:
                peak = cap
        p2, dd, ddp = C.INITIAL, 0.0, 0.0
        for _, v in eq:
            p2 = max(p2, v)
            dd = max(dd, p2 - v)
            if p2 > 0:
                ddp = max(ddp, (p2 - v) / p2)
        return cap, ddp, dd, len(eq)

    results = []
    seqs = {}
    for pb_thr in PB_LIST:
        for cr_thr in CR_LIST:
            key = "%d_%d" % (round(pb_thr * 100), round(cr_thr * 100))
            rounds = simulate(pb_thr, cr_thr)
            seqs[key] = rounds
            for frac in FRAC_LIST:
                cap, ddp, dd, n = replay(rounds, frac)
                results.append({"pb": round(pb_thr * 100), "cr": round(cr_thr * 100),
                                "frac": round(frac * 100), "final": cap,
                                "cagr": (cap / C.INITIAL) ** (1 / 11.74) - 1,
                                "ddp": ddp, "dd": dd, "rounds": len(rounds)})
    json.dump(results, open(os.path.join(OUT, "sens_cap_results.json"), "w"), ensure_ascii=False)
    json.dump({k: [{kk: vv for kk, vv in r.items() if kk != "mtm"} for r in v] for k, v in seqs.items()},
              open(os.path.join(OUT, "sens_cap_seqs.json"), "w"), ensure_ascii=False)
    print("组合数", len(results))
    best = max(results, key=lambda r: r["final"])
    worst = min(results, key=lambda r: r["final"])
    print("最好: PB<%d%% 权利金>=%d%% 仓位%d%% -> %.0f (%.1f%%, 回撤%.1f%%)" %
          (best["pb"], best["cr"], best["frac"], best["final"], best["cagr"] * 100, best["ddp"] * 100))
    print("最差: PB<%d%% 权利金>=%d%% 仓位%d%% -> %.0f (%.1f%%, 回撤%.1f%%)" %
          (worst["pb"], worst["cr"], worst["frac"], worst["final"], worst["cagr"] * 100, worst["ddp"] * 100))
    for pb_thr in PB_LIST:
        row = [r for r in results if r["pb"] == round(pb_thr * 100) and r["cr"] == 30 and r["frac"] == 50]
        if row:
            r = row[0]
            print("  PB<%d%% 权利金30%% 仓位50%%: %.0f (%.1f%%) 轮数 %d" %
                  (r["pb"], r["final"], r["cagr"] * 100, r["rounds"]))


if __name__ == "__main__":
    main()
