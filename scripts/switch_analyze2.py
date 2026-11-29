# -*- coding: utf-8 -*-
"""认购腿触发阈值扫描 + switch 回撤来源."""
import bisect
import switch as S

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
calls = {r["entry_date"]: r for r in S.run_spread(etf, by_exp, px, "C")}
pmap = {r["entry_date"]: r for r in puts}

for thr in (0.60, 0.70, 0.75, 0.80, 1.01):
    merged = []
    nc = 0
    for d in sorted(set(pmap) | set(calls)):
        p = pct(d) or 0.5
        if p < 0.6:
            if d in pmap: merged.append(pmap[d])
        elif p >= thr and d in calls:
            merged.append(calls[d]); nc += 1
    s = S.sim(merged)
    cs = sum(calls[d]["pnl_yuan"] for d in calls if (pct(d) or 0.5) >= thr and (pct(d) or 0.5) >= 0.6)
    print("认购门槛 %.2f: 轮数%3d 认购%3d 期末%9.0f 年化%6.1f%% 回撤%5.1f%% 认购腿单组累计%7.0f" %
          (thr, len(merged), nc, s["final"], s["cagr"]*100, s["ddp"]*100, cs))

print()
merged = []
for d in sorted(set(pmap) | set(calls)):
    p = pct(d) or 0.5
    if p < 0.6:
        if d in pmap: merged.append(pmap[d])
    elif d in calls:
        merged.append(calls[d])
s = S.sim(merged)
peak = 0; peak_d = None; trough_d = None; dd = 0
for d, v in s["equity"]:
    if v > peak:
        peak, peak_d = v, d
    if peak - v > dd:
        dd, trough_d = peak - v, d
print("switch 最大回撤 %.0f 元, %s -> %s" % (dd, peak_d, trough_d))
by_year = {}
for r in s["rows"]:
    if r["lots"] == 0: continue
    y = r["entry"][:4]
    by_year.setdefault(y, [0, 0])
    by_year[y][0] += r["pnl"]
    by_year[y][1] += 1 if r["side"] == "C" else 0
for y in sorted(by_year):
    print("  %s pnl=%9.0f 认购轮数=%d" % (y, by_year[y][0], by_year[y][1]))
