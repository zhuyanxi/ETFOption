# -*- coding: utf-8 -*-
"""分析 switch 变体: 认购腿的贡献、最差轮次、回撤来源."""
import switch as S

etf, by_exp, px, pb = S.load()
puts = S.run_spread(etf, by_exp, px, "P")
calls = S.run_spread(etf, by_exp, px, "C")
calls.sort(key=lambda r: r["entry_date"])

per = [r["pnl_yuan"] for r in calls]
print("认购轮次 %d, 单组累计 %.0f, 均值 %.0f, 胜率 %.1f%%" %
      (len(calls), sum(per), sum(per) / len(per), sum(1 for p in per if p > 0) / len(per) * 100))
print("认购 权利金均值 %.0f, 平仓成本均值 %.0f" %
      (sum(r["credit_yuan"] for r in calls) / len(calls),
       sum(r["cost_yuan"] for r in calls) / len(calls)))
print()
print("最差 5 轮认购:")
for r in sorted(calls, key=lambda x: x["pnl_yuan"])[:5]:
    print("  %s -> %s K=%.3f pnl=%8.0f credit=%7.0f cost=%7.0f 标的 %.3f -> %.3f" %
          (r["entry_date"], r["exit_date"], r["atm_strike"], r["pnl_yuan"],
           r["credit_yuan"], r["cost_yuan"], r["underlying"], r["underlying_exit"]))
print()
print("最好 3 轮认购:")
for r in sorted(calls, key=lambda x: -x["pnl_yuan"])[:3]:
    print("  %s pnl=%8.0f 标的 %.3f -> %.3f" % (r["entry_date"], r["pnl_yuan"], r["underlying"], r["underlying_exit"]))
print()
pp = [r["pnl_yuan"] for r in puts]
print("认沽轮次 %d, 单组累计 %.0f, 均值 %.0f, 胜率 %.1f%%" %
      (len(pp), sum(pp), sum(pp) / len(pp), sum(1 for p in pp if p > 0) / len(pp) * 100))
