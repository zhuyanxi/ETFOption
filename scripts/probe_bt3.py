import csv, json, sqlite3

tag = "bt_2015-03-02_2026-11-27_30d_calendar"
rounds = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
cal = {r[0] for r in con.execute("SELECT trade_date FROM etf_daily")}

bad = []
for r in rounds:
    unit = float(r["unit_in"])
    pnl = (float(r["credit"]) - float(r["cost"])) * unit
    if abs(pnl - float(r["pnl_yuan"])) > 1.0:
        bad.append((r["entry_date"], r["credit"], r["cost"], unit, pnl, r["pnl_yuan"]))
print("pnl 不一致:", len(bad), bad[:5])

nontrading = [r["entry_date"] for r in rounds if r["entry_date"] not in cal] + \
             [r["exit_date"] for r in rounds if r["exit_date"] not in cal]
print("非交易日开/平仓:", len(nontrading), nontrading[:5])

print("\n前 6 轮关键字段:")
for r in rounds[:6]:
    print(f"  {r['entry_date']} -> {r['exit_date']} exp={r['expiry_date']}({r['expiry_days']}d) "
          f"S={r['underlying']} K={r['atm_strike']}/{r['long_strike']} w={r['width']} "
          f"credit={r['credit']} cost={r['cost']} pnl={r['pnl_yuan']} risk={r['risk_yuan']} ror={r['return_on_risk']}")

print("\n持仓天数分布:", sorted({r["days"] for r in rounds})[:10])
print("非0.1档:", [(r["entry_date"], r["width"]) for r in rounds if r["width_off_grid"] == "1"])
print("到期距开仓天数 min/max:", min(int(r["expiry_days"]) for r in rounds), max(int(r["expiry_days"]) for r in rounds))
print("同一到期月最大复用次数:", max(__import__("collections").Counter(r["expiry_date"] for r in rounds).values()))
print("\n收益/风险 极端值:")
for r in sorted(rounds, key=lambda x: float(x["return_on_risk"]))[:3] + sorted(rounds, key=lambda x: -float(x["return_on_risk"]))[:3]:
    print(f"  {r['entry_date']} pnl={r['pnl_yuan']} risk={r['risk_yuan']} ror={r['return_on_risk']} credit={r['credit']} cost={r['cost']}")
