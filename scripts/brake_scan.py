# -*- coding: utf-8 -*-
"""连续持仓 + 回撤刹车: 权益回撤超过阈值时强制空仓到下一个到期日."""
import bisect
import datetime as dt
import json
import os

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

    def run(brake):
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
                peak = cap            # 刹车后重置峰值, 冷却一个周期再恢复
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
            lots = int(C.FRAC * cap // C.MARGIN)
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
            trades.append({"开仓日": day, "平仓日": exit_date, "到期月": e,
                           "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                           "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                           "行权价": round(k1, 3), "低腿": round(k2, 3), "组数": lots,
                           "权利金/宽度": round(ratio, 4), "盈亏": round(pnl, 2),
                           "开仓资金": round(cap, 2)})
            for j in range(idx[day] + 1, idx[exit_date] + 1):
                d = cal[j]
                a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                if a is None or b is None:
                    continue
                val = a * C.unit_on(c1, d) - b * C.unit_on(c2, d)
                v = cap + lots * (credit - val)
                eq.append([d, v])
                peak = max(peak, v)
            rounds.append({"entry": day, "exit": exit_date, "lots": lots, "pnl": round(pnl, 2),
                           "cap": round(cap + pnl, 2), "ratio": round(ratio, 4)})
            cap += pnl
            peak = max(peak, cap)
            day = exit_date
        peak2, dd, ddp = C.INITIAL, 0.0, 0.0
        for _, v in eq:
            peak2 = max(peak2, v)
            dd = max(dd, peak2 - v)
            if peak2 > 0:
                ddp = max(ddp, (peak2 - v) / peak2)
        return {"brake": brake, "final": cap, "cagr": (cap / C.INITIAL) ** (1 / 11.74) - 1,
                "dd": dd, "ddp": ddp, "rounds": len(rounds), "trades": trades,
                "detail": rounds, "equity": eq, "brakes": brakes}

    out = {}
    for brake in (None, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60):
        s = run(brake)
        key = "none" if brake is None else "%d" % int(brake * 100)
        out[key] = s
        days = sum((dt.date.fromisoformat(t["平仓日"]) - dt.date.fromisoformat(t["开仓日"])).days
                   for t in s["trades"])
        print("刹车 %-4s 轮数 %2d 持仓天数 %4d 期末 %10.0f 年化 %5.1f%% 回撤 %5.1f%% 触发 %2d 次 最大手数 %4d" %
              (key, s["rounds"], days, s["final"], s["cagr"] * 100, s["ddp"] * 100,
               len(s["brakes"]), max(t["组数"] for t in s["trades"])))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk not in ("equity",)} for k, v in out.items()},
              open(os.path.join(OUT, "brake.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "brake_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
