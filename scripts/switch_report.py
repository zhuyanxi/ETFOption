# -*- coding: utf-8 -*-
"""生成 switch 报告数据."""
import bisect
import json
import os
import switch as S

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
etf, by_exp, px, pb = S.load()
pdates = [r[0] for r in pb]
pvals = [r[1] for r in pb]

def pct(d, w=60, mo=24):
    i = bisect.bisect_right(pdates, d) - 1
    if i < 0 or pvals[i] is None:
        return None
    hist = [v for v in pvals[max(0, i - w + 1):i + 1] if v is not None]
    if len(hist) < mo:
        return None
    return sum(1 for v in hist if v < pvals[i]) / len(hist)

puts = S.run_spread(etf, by_exp, px, "P")
call_list = S.run_spread(etf, by_exp, px, "C")
calls = {r["entry_date"]: r for r in call_list}
pmap = {r["entry_date"]: r for r in puts}
entries = sorted(set(pmap) | set(calls))

def build(thr_call):
    merged = []
    for d in entries:
        p = pct(d) or 0.5
        if p < 0.6:
            if d in pmap:
                merged.append(pmap[d])
        elif p >= thr_call and d in calls:
            merged.append(calls[d])
    return merged

variants = {
    "gated": ("仅认沽（PB<60% 才做，其余空仓）", [r for r in puts if (pct(r["entry_date"]) or 0.5) < 0.6]),
    "switch60": ("认沽+认购切换（PB≥60% 卖认购）", build(0.60)),
    "switch80": ("仅 PB≥80% 才卖认购", build(0.80)),
    "call_only": ("只卖认购（不看估值）", call_list),
}
out = {}
for k, (label, rs) in variants.items():
    s = S.sim(rs)
    nc = sum(1 for r in rs if r["side"] == "C")
    out[k] = {"label": label, "final": s["final"], "cagr": s["cagr"], "dd": s["dd"],
              "ddp": s["ddp"], "rounds": len(rs), "calls": nc,
              "equity": s["equity"], "rows": s["rows"]}
    print("%-32s 轮数%3d 认购%3d 期末%9.0f 年化%6.1f%% 回撤%5.1f%%" %
          (label, len(rs), nc, s["final"], s["cagr"]*100, s["ddp"]*100))

cp = [r["pnl_yuan"] for r in call_list]
used = [r for r in call_list if (pct(r["entry_date"]) or 0.5) >= 0.6]
stats = {"call_n": len(cp), "call_sum": sum(cp), "call_avg": sum(cp)/len(cp),
         "call_win": sum(1 for x in cp if x > 0)/len(cp),
         "call_credit": sum(r["credit_yuan"] for r in call_list)/len(call_list),
         "call_cost": sum(r["cost_yuan"] for r in call_list)/len(call_list),
         "used_n": len(used), "used_sum": sum(r["pnl_yuan"] for r in used),
         "worst": [{"entry": r["entry_date"], "K": r["atm_strike"], "pnl": r["pnl_yuan"],
                    "S": r["underlying"], "Sx": r["underlying_exit"]}
                   for r in sorted(call_list, key=lambda x: x["pnl_yuan"])[:5]],
         "best": [{"entry": r["entry_date"], "pnl": r["pnl_yuan"],
                   "S": r["underlying"], "Sx": r["underlying_exit"]}
                  for r in sorted(call_list, key=lambda x: -x["pnl_yuan"])[:3]]}

by_year = {}
for r in out["switch60"]["rows"]:
    if r["lots"] == 0: continue
    y = r["entry"][:4]
    by_year.setdefault(y, {"pnl": 0, "calls": 0, "rounds": 0})
    by_year[y]["pnl"] += r["pnl"]
    by_year[y]["rounds"] += 1
    if r["side"] == "C": by_year[y]["calls"] += 1

payload = {"variants": {k: {kk: vv for kk, vv in v.items() if kk not in ("equity", "rows")} for k, v in out.items()},
           "eq_gated": out["gated"]["equity"], "eq_switch": out["switch60"]["equity"],
           "eq_switch80": out["switch80"]["equity"],
           "call_stats": stats, "yearly": by_year}
json.dump(payload, open(os.path.join(OUT, "switch_report.json"), "w"), ensure_ascii=False, indent=1)
print("call stats:", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in stats.items() if k not in ("worst", "best")})
