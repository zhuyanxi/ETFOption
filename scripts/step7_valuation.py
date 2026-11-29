# -*- coding: utf-8 -*-
"""下载上证50指数月度 PE/PB 估值并存入数据库."""
import json
import os
import sqlite3

import akshare as ak

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")


def main():
    pe = ak.stock_index_pe_lg(symbol="上证50")
    pb = ak.stock_index_pb_lg(symbol="上证50")
    pe["日期"] = pe["日期"].astype(str)
    pb["日期"] = pb["日期"].astype(str)
    pem = {r["日期"]: (r["滚动市盈率"], r["静态市盈率"]) for _, r in pe.iterrows()}
    pbm = {r["日期"]: r["市净率"] for _, r in pb.iterrows()}
    rows = []
    for d in sorted(set(pem) | set(pbm)):
        pe_ttm, pe_static = pem.get(d, (None, None))
        rows.append((d, pe_ttm, pe_static, pbm.get(d)))
    con = sqlite3.connect(DB)
    con.executescript("""
    DROP TABLE IF EXISTS index_valuation;
    CREATE TABLE index_valuation (
        trade_date TEXT PRIMARY KEY,  -- 月末日期(月度频率)
        pe_ttm REAL,                  -- 滚动市盈率
        pe_static REAL,               -- 静态市盈率
        pb REAL                       -- 市净率
    );
    """)
    con.executemany("INSERT OR REPLACE INTO index_valuation VALUES (?,?,?,?)", rows)
    con.commit()
    print("rows:", len(rows), rows[0], "->", rows[-1])
    latest = con.execute("SELECT * FROM index_valuation ORDER BY trade_date DESC LIMIT 3").fetchall()
    for r in latest:
        print("  ", r)
    con.close()
    json.dump(rows, open(os.path.join(OUT, "index_valuation.json"), "w"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
