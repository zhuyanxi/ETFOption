# -*- coding: utf-8 -*-
"""连续持仓 + 持仓期回撤止损(真正压回撤的刹车)."""
import bisect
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

    def run(stop):
        cap = C.INITIAL
        eq, trades, rounds, stops = [], [], [], []
        peak = C.INITIAL
        day = cal[idx[C.START]]
        guard = 0
        while guard < 5000:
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
            e, exit_date, (c1, c2, k1, k2, credit, ratio) = r
            lots = int(C.FRAC * cap // C.MARGIN)
            if lots < 1:
                break
            stopped = None
            for j in range(idx[day] + 1, idx[exit_date] + 1):
                d = cal[j]
                a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                if a is None or b is None:
                    continue
                val = a * C.unit_on(c1, d) - b * C.unit_on(c2, d)
                v = cap + lots * (credit - val)
                eq.append([d, v])
                peak = max(peak, v)
                if stop is not None and (peak - v) / peak > stop:
                    stopped = (d, val)
                    break
            if stopped:
                d, val = stopped
                cost = val
                pnl = lots * (credit - cost) - lots * C.FEE * 4
                exit_used = d
                stops.append({"开仓日": day, "止损日": d, "组数": lots, "盈亏": round(pnl, 2)})
            else:
                q1 = px.get((c1["security_id"], exit_date))
                q2 = px.get((c2["security_id"], exit_date))
                if q1 is None or q2 is None:
                    q1, q2 = px.get((c1["security_id"], day)), px.get((c2["security_id"], day))
                u1x, u2x = C.unit_on(c1, exit_date), C.unit_on(c2, exit_date)
                cost = q1 * u1x - q2 * u2x
                pnl = lots * (credit - cost) - lots * C.FEE * 4
                exit_used = exit_date
            trades.append({"开仓日": day, "平仓日": exit_used, "到期月": e, "止损": bool(stopped),
                           "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                           "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                           "行权价": round(k1, 3), "低腿": round(k2, 3), "组数": lots,
                           "权利金/宽度": round(ratio, 4), "盈亏": round(pnl, 2),
                           "开仓资金": round(cap, 2)})
            rounds.append({"entry": day, "exit": exit_used, "lots": lots, "pnl": round(pnl, 2),
                           "cap": round(cap + pnl, 2), "ratio": round(ratio, 4), "止损": bool(stopped)})
            cap += pnl
            peak = max(peak, cap)
            if stopped:
                # 止损后冷却到下一个到期日再判断
                nxt = next((x for x in expiries if x in idx and x > exit_used), None)
                if nxt is None:
                    break
                day = cal[idx[nxt]]
            else:
                day = cal[idx[exit_used]] if exit_used in idx else exit_date
        peak2, dd, ddp = C.INITIAL, 0.0, 0.0
        for _, v in eq:
            peak2 = max(peak2, v)
            dd = max(dd, peak2 - v)
            if peak2 > 0:
                ddp = max(ddp, (peak2 - v) / peak2)
        return {"stop": stop, "final": cap, "cagr": (cap / C.INITIAL) ** (1 / 11.74) - 1,
                "dd": dd, "ddp": ddp, "rounds": len(rounds), "trades": trades,
                "detail": rounds, "equity": eq, "stops": stops}

    out = {}
    for stop in (None, 0.25, 0.30, 0.35):
        s = run(stop)
        key = "none" if stop is None else "%d" % int(stop * 100)
        out[key] = s
        print("止损 %-4s 轮数 %2d 止损 %2d 次 期末 %10.0f 年化 %5.1f%% 回撤 %5.1f%% 胜率 %.0f%%" %
              (key, s["rounds"], len(s["stops"]), s["final"], s["cagr"] * 100, s["ddp"] * 100,
               sum(1 for t in s["trades"] if t["盈亏"] > 0) / len(s["trades"]) * 100))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk not in ("equity",)} for k, v in out.items()},
              open(os.path.join(OUT, "stop.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "stop_eq.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
