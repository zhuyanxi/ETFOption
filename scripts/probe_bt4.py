import csv, sqlite3, datetime as dt
from collections import defaultdict

tag = "bt_2015-03-02_2026-11-27_30d_calendar"
R = list(csv.DictReader(open(f"/Volumes/Extend1T/DSH/ETFOption/output/{tag}_rounds.csv", encoding="utf-8")))
con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
con.row_factory = sqlite3.Row
q = lambda s, a=(): [dict(r) for r in con.execute(s, a).fetchall()]

# a) 手工核对第一轮
r0 = R[0]
etf = q("SELECT close FROM etf_daily WHERE trade_date=?", (r0["entry_date"],))[0]["close"]
p1 = q("SELECT * FROM option_daily WHERE security_id=? AND trade_date=?", (r0["short_id"], r0["entry_date"]))
p2 = q("SELECT * FROM option_daily WHERE security_id=? AND trade_date=?", (r0["long_id"], r0["entry_date"]))
print("round1 ETF close:", etf, "卖腿:", p1[0]["close"] if p1 else None, "买腿:", p2[0]["close"] if p2 else None)
print("  合约:", r0["short_symbol"], r0["long_symbol"], "到期", r0["expiry_date"])

# b) ATM 是否最近
bad_atm = []
for r in R:
    S = float(r["underlying"]); K = float(r["atm_strike"])
    row = q("""SELECT MIN(ABS(strike-?)) d FROM option_contract
               WHERE expiry_month=? AND side='P' AND list_date<=? AND expiry_date>=?""",
            (S, r["expiry_date"][:7], r["entry_date"], r["entry_date"]))
    best = row[0]["d"]
    if abs(abs(K - S) - best) > 1e-9:
        bad_atm.append((r["entry_date"], S, K, best))
print("ATM 非最近档:", len(bad_atm), bad_atm[:3])

# c) 到期选择是否最近可行
bad_exp = []
for r in R:
    planned = r["exit_date"]
    row = q("""SELECT MIN(expiry_date) e FROM option_contract
               WHERE side='P' AND list_date<=? AND expiry_date>? AND expiry_date>?""",
            (r["entry_date"], r["entry_date"], planned))
    e = row[0]["e"]
    if e != r["expiry_date"]:
        bad_exp.append((r["entry_date"], planned, r["expiry_date"], e))
print("到期月非最近可行:", len(bad_exp), bad_exp[:3])

# f) 轮次是否首尾相接
gaps = [(a["exit_date"], b["entry_date"]) for a, b in zip(R, R[1:]) if a["exit_date"] != b["entry_date"]]
print("不首尾相接的轮次:", len(gaps), gaps[:3])

# 每轮实际用的两条腿是否同月同侧
mismatch = [r for r in R if q("SELECT expiry_month, side FROM option_contract WHERE security_id=?", (r["long_id"],))[0]
            != q("SELECT expiry_month, side FROM option_contract WHERE security_id=?", (r["short_id"],))[0]]
print("两腿不同月/不同侧:", len(mismatch))

# 平仓价是否落在合约存续期内
bad_life = [r for r in R if q("SELECT 1 FROM option_contract WHERE security_id=? AND list_date<=? AND expiry_date>=?",
                              (r["short_id"], r["exit_date"], r["exit_date"])) == []]
print("平仓日超出短腿存续期:", len(bad_life))
