# -*- coding: utf-8 -*-
"""Step 1: 下载 399101 中小企业综合指数 全部样本股 (深交所官方接口)。"""
import csv
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import (OUT, RAW, SZSE_CONS, SZSE_HEADERS, http_get_json, log, save_json)

INDEX_CODE = "399101"
PAGE_SIZE = 10


def main():
    rows, as_of = [], None
    page = 1
    while True:
        params = {
            "SHOWTYPE": "JSON",
            "CATALOGID": "1747",
            "PAGENO": str(page),
            "PAGESIZE": str(PAGE_SIZE),
            "ZSDM": INDEX_CODE,
        }
        d = http_get_json(SZSE_CONS, headers=SZSE_HEADERS, params=params, timeout=30)
        meta = d[0]["metadata"]
        data = d[0].get("data") or []
        if as_of is None:
            # subname: "399101 中小企业综合指数 2026-12-01"
            parts = (meta.get("subname") or "").split()
            as_of = parts[-1] if parts else ""
        for r in data:
            rows.append({
                "index_code": INDEX_CODE,
                "stock_code": str(r["zqdm"]).zfill(6),
                "stock_name": html.unescape(str(r["zqjc"])).replace("\xa0", "").replace(" ", ""),
                "total_shares": r.get("zgb", ""),
                "float_shares": r.get("ltgb", ""),
                "industry": r.get("hylb", ""),
                "calc_flag": r.get("nrzsjs", ""),
                "constituents_as_of": as_of,
            })
        page_count = int(meta.get("pagecount") or 0)
        if page % 10 == 0:
            log("constituents page %d/%d rows=%d", page, page_count, len(rows))
        if page >= page_count:
            break
        page += 1

    # 去重 + 按代码排序
    seen, uniq = set(), []
    for r in rows:
        if r["stock_code"] in seen:
            continue
        seen.add(r["stock_code"])
        uniq.append(r)
    uniq.sort(key=lambda x: x["stock_code"])

    out_csv = os.path.join(OUT, "399101_constituents.csv")
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(uniq[0].keys()))
        w.writeheader()
        w.writerows(uniq)

    save_json(os.path.join(RAW, "constituents_meta.json"), {
        "index_code": INDEX_CODE,
        "index_name": "中小企业综合指数 (中小综指)",
        "source": "深交所官网 CATALOGID=1747 指数样本股接口",
        "as_of": as_of,
        "count": len(uniq),
        "csv": os.path.basename(out_csv),
    })
    log("constituents saved: %d stocks, as_of=%s -> %s", len(uniq), as_of, out_csv)


if __name__ == "__main__":
    main()
