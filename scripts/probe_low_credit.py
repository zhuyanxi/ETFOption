# -*- coding: utf-8 -*-
"""低权利金探测: 正常条件不满足时, 按 (PB<70% 且 权利金/宽度 <= 30%) 逐日探测."""
import bisect
import json
import os

import fallback_probe as F

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
NORM_PB, NORM_CREDIT = 0.60, 0.30


def run(probe_pb, credit_max, data):
    etf, by_exp, px, pb = data
    pdates = [r[0] for r in pb]; pvals = [r[1] for r in pb]
    cal = sorted(etf)
    idx = {d: i for i, d in enumerate(cal)}
    expiries = [e for e in sorted(by_exp) if e >= F.START]

    def pct(d, w=60, mo=24):
        i = bisect.bisect_right(pdates, d) - 1
        if i < 0 or pvals[i] is None:
            return None
        hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < pvals[i]) / len(hist)

    cap = F.INITIAL
    eq, trades, rounds = [], [], []
    prev_exp = None
    for e in expiries:
        if e not in idx:
            break
        exit_i = idx[e] - F.EXIT_BEFORE
        start_day = cal[idx[F.START]] if prev_exp is None else (prev_exp if prev_exp in idx else None)
        if start_day is None or exit_i <= idx[start_day]:
            prev_exp = e
            continue
        exit_date = cal[exit_i]
        mode, entry, got = None, None, None
        p0 = pct(start_day)
        g0 = F.credit_ratio(by_exp, px, e, start_day, etf[start_day])
        if g0 and p0 is not None and p0 < NORM_PB and g0["ratio"] >= NORM_CREDIT:
            mode, entry, got = "正常", start_day, g0
        else:
            for j in range(idx[start_day] + 1, exit_i):
                d = cal[j]
                pd_ = pct(d)
                if pd_ is None or pd_ >= probe_pb:
                    continue
                g = F.credit_ratio(by_exp, px, e, d, etf[d])
                if g and g["ratio"] <= credit_max:
                    mode, entry, got = "探测", d, g
                    break
        if got:
            lots = int(F.FRAC * cap // F.MARGIN)
            if lots >= 1:
                c1, c2 = got["c1"], got["c2"]
                q1 = px.get((c1["security_id"], exit_date))
                q2 = px.get((c2["security_id"], exit_date))
                if q1 is None or q2 is None:
                    q1, q2 = px.get((c1["security_id"], entry)), px.get((c2["security_id"], entry))
                u1x, u2x = F.unit_on(c1, exit_date), F.unit_on(c2, exit_date)
                cost = q1 * u1x - q2 * u2x
                pnl_per = got["credit"] - cost - F.FEE * 4
                pnl = lots * pnl_per
                trades.append({"开仓日": entry, "平仓日": exit_date, "模式": mode,
                               "卖腿代码": c1["contract_id"], "卖腿名称": c1["symbol"],
                               "买腿代码": c2["contract_id"], "买腿名称": c2["symbol"],
                               "行权价": round(got["k1"], 3), "低腿": round(got["k2"], 3),
                               "组数": lots, "权利金(元/组)": round(got["credit"], 2),
                               "权利金/宽度": round(got["ratio"], 4),
                               "平仓成本(元/组)": round(cost, 2),
                               "手续费(元/组)": F.FEE * 4,
                               "盈亏(元)": round(pnl, 2), "开仓资金": round(cap, 2)})
                for j in range(idx[entry] + 1, exit_i + 1):
                    d = cal[j]
                    a = px.get((c1["security_id"], d)); b = px.get((c2["security_id"], d))
                    if a is None or b is None:
                        continue
                    val = a * F.unit_on(c1, d) - b * F.unit_on(c2, d)
                    eq.append([d, cap + lots * (got["credit"] - val)])
                rounds.append({"entry": entry, "exit": exit_date, "mode": mode, "lots": lots,
                               "pnl": round(pnl, 2), "cap": round(cap + pnl, 2),
                               "ratio": round(got["ratio"], 4)})
                cap += pnl
        prev_exp = e

    peak, dd, ddp = F.INITIAL, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    probe = [r for r in rounds if r["mode"] == "探测"]
    return {"probe_pb": probe_pb, "credit_max": credit_max,
            "rounds": len(rounds), "probe_n": len(probe),
            "probe_pnl": round(sum(r["pnl"] for r in probe), 0),
            "probe_win": (sum(1 for r in probe if r["pnl"] > 0) / len(probe)) if probe else None,
            "final": cap, "cagr": (cap / F.INITIAL) ** (1 / 11.74) - 1,
            "dd": dd, "ddp": ddp, "equity": eq, "trades": trades, "detail": rounds}


def main():
    data = F.load()
    res = {}
    for ppb, cmax in ((0.70, 0.30), (0.70, 0.25), (0.60, 0.30), (0.70, 0.35)):
        r = run(ppb, cmax, data)
        key = "%d_%d" % (int(ppb * 100), int(cmax * 100))
        res[key] = {k: v for k, v in r.items() if k not in ("equity", "trades", "detail")}
        json.dump(r, open(os.path.join(OUT, "probeL_%s.json" % key), "w"), ensure_ascii=False, indent=1)
        print("探测 PB<%d%% 且权利金<=%d%%: 轮数 %d (探测 %d) 期末 %9.0f 年化 %5.1f%% 回撤 %5.1f%% 探测盈亏 %9.0f 胜率 %s" %
              (ppb * 100, cmax * 100, r["rounds"], r["probe_n"], r["final"], r["cagr"] * 100,
               r["ddp"] * 100, r["probe_pnl"],
               "–" if r["probe_win"] is None else "%.0f%%" % (r["probe_win"] * 100)))
    json.dump(res, open(os.path.join(OUT, "probeL_matrix.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
