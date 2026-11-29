import csv, json
from collections import Counter

tag = "bt_2015-03-02_2026-11-27_30d_calendar"
rounds = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
daily = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_daily.csv", encoding="utf-8")))

rp = sum(float(r["pnl_yuan"]) for r in rounds)
dp = sum(float(r["pnl_yuan"]) for r in daily)
print(f"rounds={len(rounds)} daily_rows={len(daily)}")
print(f"sum(round pnl)={rp:,.2f}  sum(daily pnl)={dp:,.2f}  diff={rp-dp:,.6f}")

print("stale entry/exit:", sum(int(r["stale_entry"]) for r in rounds), sum(int(r["stale_exit"]) for r in rounds))
print("truncated:", sum(int(r["truncated"]) for r in rounds))
print("width distribution:", Counter(r["width"] for r in rounds))
print("days held:", Counter(r["days"] for r in rounds).most_common(8))
print("adjusted legs:", sum(1 for r in rounds if r["short_adj"]=="1" or r["long_adj"]=="1"))

# 到期距今天数
gaps = [ (int(r["days"]), r["entry_date"], r["expiry_date"]) for r in rounds ]
print("同一到期月被多次使用的最大值:", Counter(r["expiry_date"] for r in rounds).most_common(3))

print()
print("前 5 轮:")
for r in rounds[:5]:
    print(f"  {r['entry_date']} -> {r['exit_date']} exp {r['expiry_date']} S={r['underlying']} "
          f"K={r['atm_strike']}/{r['long_strike']} credit={r['credit']} cost={r['cost']} pnl={r['pnl_yuan']}")
print()
print("最赚/最亏:")
for r in sorted(rounds, key=lambda x: -float(x["pnl_yuan"]))[:3]:
    print("  +", r["entry_date"], r["expiry_date"], r["atm_strike"], r["pnl_yuan"], "credit", r["credit"], "cost", r["cost"])
for r in sorted(rounds, key=lambda x: float(x["pnl_yuan"]))[:3]:
    print("  -", r["entry_date"], r["expiry_date"], r["atm_strike"], r["pnl_yuan"], "credit", r["credit"], "cost", r["cost"])
print()
print("按年:")
s = json.load(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_summary.json", encoding="utf-8"))["summary"]
for y, v in s["yearly"].items():
    print(f"  {y}: rounds={v['rounds']:3d} pnl={v['pnl']:>10,.0f} win={v['win_rate']}")
print()
print("daily stats:", s["daily"])
print("total pnl:", s["total_pnl"], "max dd:", s["max_drawdown"], "pf:", s["profit_factor"])
