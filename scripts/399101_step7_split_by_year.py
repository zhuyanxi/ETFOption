# -*- coding: utf-8 -*-
"""Step 7: 将 399101_stocks_kline.parquet 按自然年拆分为多个 parquet 文件.

输出目录: 399101/stocks_kline_by_year/
输出文件: 399101_stocks_kline_{year}.parquet  (2004 ... 2026)
另输出:   manifest.csv  (每年行数/日期区间/文件大小)
"""
import csv
import os
import sys

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import OUT, log

SRC = os.path.join(OUT, "399101_stocks_kline.parquet")
DST_DIR = os.path.join(OUT, "stocks_kline_by_year")


def main():
    os.makedirs(DST_DIR, exist_ok=True)
    table = pq.read_table(SRC)
    schema = table.schema
    log("source: %d rows, %d cols", table.num_rows, table.num_columns)

    year_arr = pc.year(table["trade_date"])
    years = sorted(int(v.as_py()) for v in pc.unique(year_arr))
    log("years: %s", years)

    manifest = []
    n_total = 0
    for y in years:
        sub = table.filter(pc.equal(year_arr, y))
        path = os.path.join(DST_DIR, f"399101_stocks_kline_{y}.parquet")
        pq.write_table(sub, path, compression="zstd")
        n_total += sub.num_rows
        dates = sub["trade_date"]
        info = {
            "year": y,
            "rows": sub.num_rows,
            "stocks": len(pc.unique(sub["stock_code"])),
            "start": str(pc.min(dates).as_py()),
            "end": str(pc.max(dates).as_py()),
            "bytes": os.path.getsize(path),
            "file": os.path.basename(path),
        }
        manifest.append(info)
        log("%s: rows=%d stocks=%d %s ~ %s (%.1f MB)", y, info["rows"], info["stocks"],
            info["start"], info["end"], info["bytes"] / 1e6)

    assert n_total == table.num_rows, (n_total, table.num_rows)
    log("row check passed: %d = %d", n_total, table.num_rows)

    man_path = os.path.join(DST_DIR, "manifest.csv")
    with open(man_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["year", "rows", "stocks", "start", "end", "bytes", "file"])
        w.writeheader()
        w.writerows(manifest)
    log("manifest -> %s", man_path)


if __name__ == "__main__":
    main()
