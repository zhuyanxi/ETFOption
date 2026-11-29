import sqlite3
from collections import Counter, defaultdict

con = sqlite3.connect("/Volumes/Extend1T/DSH/ETFOption/510050_options.sqlite")
con.row_factory = sqlite3.Row
q = lambda s, a=(): [dict(r) for r in con.execute(s, a).fetchall()]

print("== 每个到期月的行权价档位数与间距 (抽样)")
for m in ("2015-06", "2018-06", "2020-06", "2023-06", "2024-06", "2025-06", "2026-06"):
    rows = q("SELECT DISTINCT strike FROM option_contract WHERE expiry_month=? AND side='P' ORDER BY strike", (m,))
    ks = [r["strike"] for r in rows]
    gaps = sorted(set(round(b - a, 4) for a, b in zip(ks, ks[1:])))
    print(f"  {m}: n={len(ks)} range={ks[0] if ks else None}..{ks[-1] if ks else None} gaps={gaps}")
    print("       ", ks[:14])

print()
print("== ETF 收盘价区间")
for r in q("SELECT MIN(close) mn, MAX(close) mx FROM etf_daily WHERE trade_date>='2015-02-09'"):
    print("  ", r)

print()
print("== 某天 2024-06-21 全部认沽 (到期2024-07) 收盘价")
for r in q("""SELECT c.strike, c.security_id, d.close, d.volume
              FROM option_contract c LEFT JOIN option_daily d
                ON d.security_id=c.security_id AND d.trade_date='2024-06-21'
              WHERE c.expiry_month='2024-07' AND c.side='P'
              ORDER BY c.strike"""):
    print("  ", r)
