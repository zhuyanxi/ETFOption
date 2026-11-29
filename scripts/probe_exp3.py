import csv, sqlite3

tag = "bt_exp_2015-03-02_2026-11-27"
R = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
con.row_factory = sqlite3.Row
etf = {r["trade_date"]: r["close"] for r in con.execute("SELECT trade_date, close FROM etf_daily")}
con_map = {r["security_id"]: dict(r) for r in con.execute("SELECT * FROM option_contract")}
px = {}
for r in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
    px[(r["security_id"], r["trade_date"])] = r["close"]


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"]:
        return c["strike_after_adjust"] or c["strike"]
    return c["strike"]


devs = []
for r in R:
    if r["truncated"] == "1":
        continue
    d = r["exit_date"]
    S = etf[d]
    c1, c2 = con_map[r["short_id"]], con_map[r["long_id"]]
    intr = max(0.0, strike_on(c1, d) - S) - max(0.0, strike_on(c2, d) - S)
    t1 = px.get((r["short_id"], d))
    t2 = px.get((r["long_id"], d))
    if t1 is not None and t2 is not None:
        devs.append((abs((t1 - t2) - intr), d, t1 - t2, intr))

devs.sort(reverse=True)
print("可比的到期轮次:", len(devs))
print("|最后成交价差 - 内在价值| > 0.002 的轮数:", sum(1 for d in devs if d[0] > 0.002))
print("> 0.01 的轮数:", sum(1 for d in devs if d[0] > 0.01))
print("最大偏差:", round(devs[0][0], 4), devs[0][1:])
print("平均偏差:", round(sum(d[0] for d in devs)/len(devs), 5))
print("\n前 5:")
for d in devs[:5]:
    print("  ", round(d[0], 4), d[1], "traded", round(d[2], 4), "intrinsic", round(d[3], 4))

# 手工核对最差一轮
r = min(R, key=lambda x: float(x["pnl_yuan"]))
c1, c2 = con_map[r["short_id"]], con_map[r["long_id"]]
d = r["exit_date"]
print("\n最差一轮:", r["entry_date"], "->", d, "S", r["underlying"], "->", r["underlying_exit"])
print("  卖腿", r["short_symbol"], "entry", r["entry_short"], "strike_on(exit)", strike_on(c1, d), "unit", r["unit_short_in"], "->", r["unit_short_out"])
print("  买腿", r["long_symbol"], "entry", r["entry_long"], "strike_on(exit)", strike_on(c2, d))
print("  intrinsic:", max(0.0, strike_on(c1, d) - etf[d]), max(0.0, strike_on(c2, d) - etf[d]))
print("  credit_yuan", r["credit_yuan"], "cost_yuan", r["cost_yuan"], "pnl", r["pnl_yuan"], "risk", r["risk_yuan"])
