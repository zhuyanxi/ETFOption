import csv, sqlite3
tag = "bt_exp_2015-03-02_2026-11-27"
R = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
con.row_factory = sqlite3.Row
etf = {r["trade_date"]: r["close"] for r in con.execute("SELECT trade_date, close FROM etf_daily")}

print("rounds:", len(R))
print("settled fallback:", sum(int(r["settled"]) for r in R), " stale_exit:", sum(int(r["stale_exit"]) for r in R))
print("days held: min", min(int(r["days"]) for r in R), "max", max(int(r["days"]) for r in R),
      "avg", round(sum(int(r["days"]) for r in R)/len(R), 1))
print("width:", {w: sum(1 for r in R if r["width"] == w) for w in {r["width"] for r in R}})
print("entry==prev expiry:", all(a["exit_date"] == b["entry_date"] for a, b in zip(R, R[1:])))
print("entry on expiry day except first:", sum(1 for a, b in zip(R, R[1:]) if b["entry_date"] == a["expiry_date"]))

# 到期日收盘价 vs 内在价值
diffs = []
for r in R:
    if r["truncated"] == "1":
        continue
    S = etf.get(r["exit_date"])
    if S is None:
        continue
    K1, K2 = float(r["atm_strike"]), float(r["long_strike"])
    intr = max(0.0, K1 - S) - max(0.0, K2 - S)
    traded = float(r["cost"])
    diffs.append((traded - intr, r["exit_date"], traded, intr, S, K1))
bad = [d for d in diffs if abs(d[0]) > 0.002]
print("expiry exit: n=", len(diffs), " |traded-intrinsic|>0.002:", len(bad))
for d in sorted(diffs, key=lambda x: -abs(x[0]))[:6]:
    print("  ", d)
print("avg diff:", round(sum(d[0] for d in diffs)/len(diffs), 5))
