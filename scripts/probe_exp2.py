import csv, sqlite3, statistics as st
from collections import Counter

tag = "bt_exp_2015-03-02_2026-11-27"
R = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
con.row_factory = sqlite3.Row
etf = {r[0]: r[1] for r in con.execute("SELECT trade_date, close FROM etf_daily")}

print("rounds", len(R), "sum pnl", round(sum(float(r["pnl_yuan"]) for r in R), 2))
print("truncated", sum(int(r["truncated"]) for r in R), "settled", sum(int(r["settled"]) for r in R))
print("days held min/max/avg", min(int(r["days"]) for r in R), max(int(r["days"]) for r in R),
      round(st.mean(int(r["days"]) for r in R), 1))
print("width", Counter(r["width"] for r in R))
print("adjusted legs", sum(1 for r in R if r["short_adj"] == "1" or r["long_adj"] == "1"))
print("entry == prev expiry:", all(a["exit_date"] == b["entry_date"] for a, b in zip(R, R[1:])))
print("expiry == exit (non-truncated):", all(r["expiry_date"] == r["exit_date"] for r in R if r["truncated"] == "0"))

# 结算价与最后成交价差异 (仅非截断轮)
diffs = []
for r in R:
    if r["truncated"] == "1":
        continue
    S = etf[r["exit_date"]]
    K1, K2 = float(r["atm_strike"]), float(r["long_strike"])
    intr = max(0, K1 - S) - max(0, K2 - S)
    diffs.append(abs(intr - float(r["cost"])))
print("intrinsic vs recorded cost: max diff", round(max(diffs), 6), "(应为 0, 因为已改用内在价值)")

# 胜率/盈亏比/年表
S = {}
for r in R:
    y = r["entry_date"][:4]
    S.setdefault(y, [0, 0.0])
    S[y][0] += 1
    S[y][1] += float(r["pnl_yuan"])
print("\n逐年:")
for y in sorted(S):
    print(f"  {y}: {S[y][0]:3d} 轮  {S[y][1]:>9,.0f} 元")

print("\n最大 5 笔盈利/亏损:")
for r in sorted(R, key=lambda x: -float(x["pnl_yuan"]))[:3]:
    print("  +", r["entry_date"], r["expiry_date"], r["underlying"], "->", r["underlying_exit"],
          "K", r["atm_strike"], "/", r["long_strike"], "credit", r["credit_yuan"], "cost", r["cost_yuan"], "pnl", r["pnl_yuan"])
for r in sorted(R, key=lambda x: float(x["pnl_yuan"]))[:3]:
    print("  -", r["entry_date"], r["expiry_date"], r["underlying"], "->", r["underlying_exit"],
          "K", r["atm_strike"], "/", r["long_strike"], "credit", r["credit_yuan"], "cost", r["cost_yuan"], "pnl", r["pnl_yuan"])
