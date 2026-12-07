# -*- coding: utf-8 -*-
"""连续持仓 + 回撤冷却 + 自定义保证金比例: 完整跑一版(含每轮明细)."""
import bisect
import datetime as dt
import json
import os
import statistics as st

import continuous_entry as C

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def main():
    etf, by_exp, px, pb = C.load()
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= C.START]

    def pct(d, w=60, mo=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    def try_open(day):
        S = etf[day]
        for e in expiries:
            if e in idx:
                j = idx[e] - C.EXIT_BEFORE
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
            got = C.pick(by_exp, e, day, S)
            if not got:
                return None
            c1, c2, k1, k2 = got
            p1, p2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            if p1 is None or p2 is None:
                return None
            u1, u2 = C.unit_on(c1, day), C.unit_on(c2, day)
            credit = p1 * u1 - p2 * u2
            width = abs(k1 - k2) * u1
            if width <= 0 or credit < C.MIN_CREDIT * width:
                return None
            return e, exit_date, (c1, c2, k1, k2, credit, credit / width)
        return None

    def run(frac, brake):
        cap = C.INITIAL
        eq, trades, rounds, brakes = [], [], [], []
        peak = C.INITIAL
        day = cal[idx[C.START]]
        guard = 0
        while guard < 5000:
            guard += 1
            if day not in idx or idx[day] >= len(cal) - 1:
                break
            dd_now = (peak - cap) / peak if peak > 0 else 0.0
            if brake is not None and dd_now > brake:
                brakes.append({"date": day, "dd": round(dd_now, 4), "cap": round(cap, 0)})
                peak = cap
                nxt = next((x for x in expiries if x in idx and x > day), None)
                if nxt is None:
                    break
                day = cal[idx[nxt]]
                continue
            r = try_open(day)
            if not r:
                nxt = next((x for x in expiries if x in idx and x > day), None)
                if nxt is None:
                    break
                day = cal[idx[nxt]]
                continue
            e, exit_date, (c1, c2, k1, k2, credit, ratio) = r
            lots = int(frac * cap // C.MARGIN)
            if lots < 1:
                break
            q1 = px.get((c1["security_id"], exit_date))
            q2 = px.get((c2["security_id"], exit_date))
            if q1 is None or q2 is None:
                q1, q2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
            u1x, u2x = C.unit_on(c1, exit_date), C.unit_on(c2, exit_date)
            cost = q1 * u1x - q2 * u2x
            pnl_per = credit - cost - C.FEE * 4
            pnl = lots * pnl_per
            for j in range(idx[day] + 1, idx[exit_date] + 1):
                d = cal[j]
                a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                if a is None or b is None:
                    continue
                val = a * C.unit_on(c1, d) - b * C.unit_on(c2, d)
                v = cap + lots * (credit - val)
                eq.append([d, v])
                peak = max(peak, v)
            trades.append({"开仓日": day, "平仓日": exit_date, "到期月": e,
                           "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                           "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                           "行权价": round(k1, 3), "低腿": round(k2, 3), "组数": lots,
                           "权利金/宽度": round(ratio, 4), "平仓成本(元/组)": round(cost, 2),
                           "单组盈亏": round(pnl_per, 2), "盈亏": round(pnl, 2),
                           "开仓资金": round(cap, 2), "标的开仓": round(etf[day], 3),
                           "标的平仓": round(etf[exit_date], 3), "PB分位": round((pct(day) or 0) * 100, 1)})
            rounds.append({"entry": day, "exit": exit_date, "expiry": e, "lots": lots,
                           "ratio": round(ratio, 4), "pnl": round(pnl, 2),
                           "cap_before": round(cap, 2), "cap_after": round(cap + pnl, 2),
                           "S_in": round(etf[day], 3), "S_out": round(etf[exit_date], 3),
                           "per": round(pnl_per, 2), "k1": round(k1, 3), "k2": round(k2, 3)})
            cap += pnl
            peak = max(peak, cap)
            day = exit_date
        peak2, dd, ddp = C.INITIAL, 0.0, 0.0
        for _, v in eq:
            peak2 = max(peak2, v)
            dd = max(dd, peak2 - v)
            if peak2 > 0:
                ddp = max(ddp, (peak2 - v) / peak2)
        return {"frac": frac, "brake": brake, "final": cap,
                "cagr": (cap / C.INITIAL) ** (1 / 11.74) - 1, "dd": dd, "ddp": ddp,
                "rounds": len(rounds), "trades": trades, "detail": rounds,
                "equity": eq, "brakes": brakes}

    out = {}
    for frac, brake, key in ((0.35, 0.30, "combo"), (0.35, None, "f35"),
                             (0.30, 0.30, "f30"), (0.40, 0.30, "f40"), (0.50, 0.30, "f50")):
        s = run(frac, brake)
        out[key] = s
        days = sum((dt.date.fromisoformat(t["平仓日"]) - dt.date.fromisoformat(t["开仓日"])).days
                   for t in s["trades"])
        print("%-6s frac %2d%% 轮数 %2d 持仓 %4d 天 期末 %10.0f 年化 %5.1f%% 回撤 %5.1f%% 最大手数 %4d 触发 %d" %
              (key, frac * 100, s["rounds"], days, s["final"], s["cagr"] * 100, s["ddp"] * 100,
               max(t["组数"] for t in s["trades"]), len(s["brakes"])))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "combo.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "combo_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
