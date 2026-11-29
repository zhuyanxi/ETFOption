# -*- coding: utf-8 -*-
"""日频探测 PB 分位: 空仓期一旦分位<60% 立即开仓, 不再等下一个到期日."""
import bisect
import datetime as dt
import json
import os
import sqlite3

from daily_gate import Gate, load, strike_on, unit_on, find_expiry, START, END, INITIAL, MARGIN, FEE, FRAC, WIDTH, MIN_CREDIT, EXIT_BEFORE

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def main():
    etf, by_exp, px, pb = load()
    gate = Gate(etf, pb)
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= START]

    def pct_m(d):
        p = gate.pct_monthly(d)
        return 0.5 if p is None else p

    def pct_d(d):
        return 0.5 if gate.pct(d) is None else gate.pct(d)

    def try_open(entry, exp, exit_date):
        S = etf[entry]
        cands = []
        for c in by_exp.get(exp, []):
            if c["side"] != "P" or c["list_date"] > entry or c["expiry_date"] < entry:
                continue
            cands.append((c, strike_on(c, entry)))
        if len(cands) < 2:
            return None
        cands.sort(key=lambda x: x[1])          # 与引擎一致: 平价并列时取低行权价
        c1, k1 = min(cands, key=lambda x: abs(x[1] - S))
        lowers = [x for x in cands if x[1] < k1 - 1e-9]
        if not lowers:
            return None
        c2, k2 = min(lowers, key=lambda x: abs(x[1] - (k1 - WIDTH)))
        p1, p2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
        if p1 is None or p2 is None:
            return None
        u1, u2 = unit_on(c1, entry), unit_on(c2, entry)
        credit = p1 * u1 - p2 * u2
        width = abs(k1 - k2) * u1
        if width > 0 and credit < MIN_CREDIT * width:
            return None
        q1, q2 = px.get((c1["security_id"], exit_date)), px.get((c2["security_id"], exit_date))
        if q1 is None or q2 is None:
            return None
        u1x, u2x = unit_on(c1, exit_date), unit_on(c2, exit_date)
        cost = q1 * u1x - q2 * u2x
        pnl = credit - cost - FEE * 4
        daily = []
        for i in range(idx[entry] + 1, idx[exit_date] + 1):
            d = cal[i]
            a, b = px.get((c1["security_id"], d)), px.get((c2["security_id"], d))
            if a is None or b is None:
                continue
            daily.append([d, -((a * unit_on(c1, d) - b * unit_on(c2, d)) - credit)])
        return {"entry": entry, "exit": exit_date, "expiry": exp, "K1": k1, "K2": k2,
                "credit": round(credit, 2), "pnl_per": round(pnl, 2), "daily": daily,
                "S": S, "Sx": etf[exit_date]}

    def run(mode):
        cap = INITIAL
        eq, rounds = [], []
        check = START
        probe = (mode == "daily")
        while True:
            if check not in idx:
                nxt = next((d for d in cal if d >= check), None)
                if nxt is None:
                    break
                check = nxt
            p = pct_d(check) if probe else pct_m(check)
            if p >= 0.6:
                if probe:
                    j = idx[check] + 1
                    if j >= len(cal):
                        break
                    check = cal[j]
                else:
                    nxt = next((e for e in expiries if e > check), None)
                    if nxt is None:
                        break
                    check = nxt
                    if mode == "mid":
                        probe = True
                continue
            exp, exit_date = find_expiry(cal, idx, expiries, check)
            if exp is None:
                break
            r = try_open(check, exp, exit_date)
            if r is None:
                if probe or mode == "daily":
                    j = idx[check] + 1
                    if j >= len(cal):
                        break
                    check = cal[j]
                else:
                    check = exp
                continue
            lots = int(FRAC * cap // MARGIN)
            if lots < 1:
                break
            for dd, cum in r["daily"]:
                eq.append([dd, cap + lots * cum])
            pnl = lots * r["pnl_per"]
            r.update({"lots": lots, "pnl": pnl, "cap_before": cap})
            rounds.append(r)
            cap += pnl
            check = exp
            probe = (mode == "daily")
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        yrs = (dt.date.fromisoformat(rounds[-1]["exit"]) - dt.date.fromisoformat(rounds[0]["entry"])).days / 365.25
        return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
                "rounds": len(rounds), "years": yrs, "equity": eq,
                "detail": [{k: v for k, v in r.items() if k != "daily"} for r in rounds]}

    out = {}
    for mode in ("monthly", "mid", "daily"):
        s = run(mode)
        out[mode] = s
        print("%-8s 期末%11.0f 年化%6.1f%% 回撤%5.1f%% (%10.0f) 轮数%3d" %
              (mode, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"], s["rounds"]))
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "equity"} for k, v in out.items()},
              open(os.path.join(OUT, "daily_gate.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({k: v["equity"] for k, v in out.items()},
              open(os.path.join(OUT, "daily_gate_eq.json"), "w"), ensure_ascii=False)
    print("monthly entries:", [r["entry"] for r in out["monthly"]["detail"]][:5])


if __name__ == "__main__":
    main()
