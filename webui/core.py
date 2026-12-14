# -*- coding: utf-8 -*-
"""回测核心: 连续持仓 + 认沽牛市价差, 可调 4 个参数.

参数:
  pb_pct   5 年 PB 分位阈值 (0~1)      例: 0.60
  credit   权利金/宽度 下限 (0~1)      例: 0.30
  frac     保证金占用比例 (0~1)        例: 0.50
  max_lots 单轮最大组数 (int|None)     例: 5000
"""
import bisect
import datetime as dt
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import continuous_entry as C  # noqa: E402

INITIAL = 300000.0
MARGIN = 1000.0
FEE = 2.5
START, END = "2015-03-02", "2026-11-27"
EXIT_BEFORE, WIDTH = 6, 0.1
YEARS = 11.74

_cache = {}


def _load():
    if "data" not in _cache:
        _cache["data"] = C.load()
    return _cache["data"]


def run(pb_pct=0.60, credit=0.30, frac=0.50, max_lots=None, slip=0.0, width=0.1):
    """slip: 每张每边的滑点(元). 1 张 = 10,000 份, 1 元/张 = 0.0001 元/份 = 1 个最小变动价位.
    width: 开仓时买入腿与 ATM 的价差(元), 默认 0.1."""
    etf, by_exp, px, pb = _load()
    pdates = [r[0] for r in pb]
    pvals = [r[1] for r in pb]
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

    def exit_of(e):
        if e in idx:
            j = idx[e] - EXIT_BEFORE
            return cal[j] if j > 0 else None
        return cal[-1]

    def try_open(day):
        p = pct(day)
        if p is None or p >= pb_pct:
            return None
        for e in expiries:
            xd = exit_of(e)
            if xd is None or xd <= day or idx[xd] <= idx[day]:
                continue
            got = C.pick(by_exp, e, day, etf[day], width)
            if not got:
                return None
            c1, c2, k1, k2 = got
            p1, p2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            if p1 is None or p2 is None:
                return None
            u1, u2 = C.unit_on(c1, day), C.unit_on(c2, day)
            cr = p1 * u1 - p2 * u2
            span = abs(k1 - k2) * u1
            if span <= 0 or cr < credit * span:
                return None
            return e, xd, (c1, c2, k1, k2, cr, cr / span, p)
        return None

    cap = INITIAL
    eq, trades = [], []
    peak = INITIAL
    day = cal[idx[START]]
    guard = 0
    while guard < 3000:
        guard += 1
        if day not in idx or idx[day] >= len(cal) - 1:
            break
        r = try_open(day)
        if not r:
            nxt = next((x for x in expiries if x in idx and x > day), None)
            if nxt is None:
                break
            day = cal[idx[nxt]]
            continue
        e, xd, (c1, c2, k1, k2, cr, ratio, p) = r
        # 一组保证金 = 价差宽度 x 10,000（价差的最大亏损），width=0.1 时即 1,000 元
        lots = int(frac * cap // (width * 10000))
        if max_lots:
            lots = min(lots, int(max_lots))
        if lots < 1:
            break
        q1 = px.get((c1["security_id"], xd))
        q2 = px.get((c2["security_id"], xd))
        if q1 is None or q2 is None:
            q1, q2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
        u1x, u2x = C.unit_on(c1, xd), C.unit_on(c2, xd)
        cost = q1 * u1x - q2 * u2x
        # 每轮 4 条腿(开仓卖/买 + 平仓买/卖), 每条腿滑点 slip 元/张
        per = cr - cost - FEE * 4 - slip * 4
        pnl = lots * per
        for j in range(idx[day] + 1, idx[xd] + 1):
            d = cal[j]
            a = px.get((c1["security_id"], d))
            b = px.get((c2["security_id"], d))
            if a is None or b is None:
                continue
            val = a * C.unit_on(c1, d) - b * C.unit_on(c2, d)
            v = cap + lots * (cr - val) - lots * slip * 2   # 开仓两条腿的滑点已发生
            eq.append([d, v])
            peak = max(peak, v)
        trades.append({"in": day, "out": xd, "exp": e,
                       "k1": round(k1, 3), "k2": round(k2, 3), "lots": lots,
                       "ratio": round(ratio, 4), "pb": round((p or 0) * 100, 1),
                       "s_in": round(etf[day], 3), "s_out": round(etf[xd], 3),
                       "per": round(per, 2), "pnl": round(pnl, 2), "cap": round(cap, 2)})
        cap += pnl
        peak = max(peak, cap)
        day = xd

    return _assemble(trades, eq, cap, pb_pct, credit, frac, max_lots, slip, width=width)


MARGIN_FLY = 2000.0
WING = 0.1


def run_butterfly(pb_pct=0.60, credit=0.30, frac=0.30, max_lots=None, slip=0.0):
    """铁蝶式: 卖 ATM 认沽 + 买(ATM-WING)认沽, 卖 ATM 认购 + 买(ATM+WING)认购.
    一组保证金 2,000 元; 权利金/宽度 = 净权利金 ÷ (WING x 10,000).
    """
    etf, by_exp, px, pb = _load()
    pdates = [r[0] for r in pb]
    pvals = [r[1] for r in pb]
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

    def exit_of(e):
        if e in idx:
            j = idx[e] - EXIT_BEFORE
            return cal[j] if j > 0 else None
        return cal[-1]

    def pick_fly(exp, day):
        itms = [(c, C.strike_on(c, day)) for c in by_exp.get(exp, [])
                if c["list_date"] <= day and c["expiry_date"] >= day]
        puts = [(c, k) for c, k in itms if c["side"] == "P"]
        calls = [(c, k) for c, k in itms if c["side"] == "C"]
        if not puts or not calls:
            return None
        S = etf[day]
        cp, K = min(puts, key=lambda x: abs(x[1] - S))
        cc = next((c for c, k in calls if abs(k - K) < 1e-9), None)
        if cc is None:
            return None
        lows = [x for x in puts if x[1] < K - 1e-9]
        highs = [x for x in calls if x[1] > K + 1e-9]
        if not lows or not highs:
            return None
        lp, kl = min(lows, key=lambda x: abs(x[1] - (K - WING)))
        lc, kh = min(highs, key=lambda x: abs(x[1] - (K + WING)))
        return cp, lp, cc, lc, K, kl, kh

    def legs_value(day, legs):
        v = 0.0
        for sign, c in zip((1, -1, 1, -1), legs):
            p = px.get((c["security_id"], day))
            if p is None:
                return None
            v += sign * p * C.unit_on(c, day)
        return v

    def try_open(day):
        p = pct(day)
        if p is None or p >= pb_pct:
            return None
        for e in expiries:
            xd = exit_of(e)
            if xd is None or xd <= day or idx[xd] <= idx[day]:
                continue
            got = pick_fly(e, day)
            if not got:
                return None
            cp, lp, cc, lc, K, kl, kh = got
            legs = (cp, lp, cc, lc)
            val = legs_value(day, legs)
            if val is None:
                return None
            width = WING * 10000.0
            if val < credit * width:
                return None
            return e, xd, (legs, K, kl, kh, val, val / width, p)
        return None

    cap = INITIAL
    eq, trades = [], []
    peak = INITIAL
    day = cal[idx[START]]
    guard = 0
    while guard < 3000:
        guard += 1
        if day not in idx or idx[day] >= len(cal) - 1:
            break
        r = try_open(day)
        if not r:
            nxt = next((x for x in expiries if x in idx and x > day), None)
            if nxt is None:
                break
            day = cal[idx[nxt]]
            continue
        e, xd, (legs, K, kl, kh, cr, ratio, p) = r
        lots = int(frac * cap // MARGIN_FLY)
        if max_lots:
            lots = min(lots, int(max_lots))
        if lots < 1:
            break
        cost = legs_value(xd, legs)
        if cost is None:
            cost = cr
        # 8 条腿: 开仓 4 + 平仓 4
        per = cr - cost - FEE * 8 - slip * 8
        pnl = lots * per
        for j in range(idx[day] + 1, idx[xd] + 1):
            d = cal[j]
            val = legs_value(d, legs)
            if val is None:
                continue
            v = cap + lots * (cr - val) - lots * slip * 4
            eq.append([d, v])
            peak = max(peak, v)
        trades.append({"in": day, "out": xd, "exp": e,
                       "k1": round(K, 3), "k2": round(kl, 3), "kh": round(kh, 3), "lots": lots,
                       "ratio": round(ratio, 4), "pb": round((p or 0) * 100, 1),
                       "s_in": round(etf[day], 3), "s_out": round(etf[xd], 3),
                       "per": round(per, 2), "pnl": round(pnl, 2), "cap": round(cap, 2)})
        cap += pnl
        peak = max(peak, cap)
        day = xd

    return _assemble(trades, eq, cap, pb_pct, credit, frac, max_lots, slip, strategy="butterfly")


def _assemble(trades, eq, final, pb_pct, credit, frac, max_lots, slip=0.0, strategy="spread", width=0.1):
    peak, dd, ddp = INITIAL, 0.0, 0.0
    peak_day = eq[0][0] if eq else None
    dd_day = None
    cur_peak, cur_peak_day = INITIAL, eq[0][0] if eq else None
    for d, v in eq:
        if v > cur_peak:
            cur_peak, cur_peak_day = v, d
        if cur_peak - v > dd:
            dd = cur_peak - v
            ddp = dd / cur_peak if cur_peak else 0
            dd_day = d
            peak_day = cur_peak_day
    # 逐年
    by = {}
    for t in trades:
        y = t["in"][:4]
        s = by.setdefault(y, {"pnl": 0.0, "n": 0, "win": 0,
                              "cap_start": t["cap"], "cap_end": t["cap"]})
        s["pnl"] += t["pnl"]
        s["n"] += 1
        s["win"] += 1 if t["pnl"] > 0 else 0
        s["cap_end"] = t["cap"] + t["pnl"]
    yearly = [{"year": y, "pnl": round(v["pnl"], 2), "n": v["n"], "win": v["win"] / v["n"],
               "cap_start": round(v["cap_start"], 2), "cap_end": round(v["cap_end"], 2),
               "ret": (v["cap_end"] / v["cap_start"] - 1) if v["cap_start"] else 0.0}
              for y, v in sorted(by.items())]
    # 月度
    monthly_pts = {}
    for d, v in eq:
        monthly_pts[d[:7]] = v
    keys = sorted(monthly_pts)
    mrets = [[keys[i], monthly_pts[keys[i]] / monthly_pts[keys[i - 1]] - 1] for i in range(1, len(keys))]
    per = [t["per"] for t in trades]
    holds = [(dt.date.fromisoformat(t["out"]) - dt.date.fromisoformat(t["in"])).days for t in trades]
    best = sorted(trades, key=lambda t: -t["pnl"])[:5]
    worst = sorted(trades, key=lambda t: t["pnl"])[:5]
    wins = [x for x in per if x > 0]
    loss = [x for x in per if x <= 0]
    # 触顶
    cap_hits = [t["in"] for t in trades if max_lots and t["lots"] >= int(max_lots)]
    return {
        "params": {"pb_pct": pb_pct, "credit": credit, "frac": frac, "max_lots": max_lots, "slip": slip,
                   "strategy": strategy, "width": width},
        "kpi": {
            "final": round(final, 2), "cagr": (final / INITIAL) ** (1 / YEARS) - 1,
            "ddp": ddp, "dd": round(dd, 2), "rounds": len(trades),
            "win": len(wins) / len(trades) if trades else 0, "win_n": len(wins),
            "max_lots": max((t["lots"] for t in trades), default=0),
            "min_lots": min((t["lots"] for t in trades), default=0),
            "hold_days": sum(holds), "avg_hold": st.mean(holds) if holds else 0,
            "per_mean": st.mean(per) if per else 0, "per_median": st.median(per) if per else 0,
            "per_win": st.mean(wins) if wins else 0, "per_loss": st.mean(loss) if loss else 0,
        },
        "dd_peak_day": peak_day, "dd_day": dd_day,
        "equity": [[d, round(v, 2)] for d, v in eq[::2]] + ([list(eq[-1])] if eq else []),
        "rounds": trades, "yearly": yearly,
        "monthly": {"mean": st.mean([r for _, r in mrets]) if mrets else 0,
                    "std": st.stdev([r for _, r in mrets]) if len(mrets) > 1 else 0,
                    "pos": sum(1 for _, r in mrets if r > 0) / len(mrets) if mrets else 0,
                    "n": len(mrets),
                    "best": max(mrets, key=lambda x: x[1]) if mrets else None,
                    "worst": min(mrets, key=lambda x: x[1]) if mrets else None},
        "best": best, "worst": worst,
        "cap_hits": cap_hits[:3],
    }


if __name__ == "__main__":
    import json
    import time
    t0 = time.time()
    r = run(0.60, 0.30, 0.50, 5000)
    print("耗时 %.1fs" % (time.time() - t0))
    print("期末 %.0f 年化 %.1f%% 回撤 %.1f%% 轮数 %d 胜率 %.1f%% 最大手数 %d" % (
        r["kpi"]["final"], r["kpi"]["cagr"] * 100, r["kpi"]["ddp"] * 100, r["kpi"]["rounds"],
        r["kpi"]["win"] * 100, r["kpi"]["max_lots"]))
    print("触顶轮次:", r["cap_hits"])
