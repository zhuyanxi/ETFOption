# -*- coding: utf-8 -*-
"""Step 4: 下载 399101 全部成分股的历史财务报表 (季报/年报)。

数据源: 东方财富 datacenter F10 财务分析接口
- RPT_F10_FINANCE_GBALANCE  资产负债表 (全量科目)
- RPT_F10_FINANCE_GINCOME   利润表   (全量科目)
- RPT_F10_FINANCE_GCASHFLOW 现金流量表 (全量科目)
- RPT_LICO_FN_CPD           主要指标 (EPS/ROE/毛利率/营收净利同比等)
每一行是一个报告期 (REPORT_DATE), 覆盖 2001 年至最新季报。
"""
import concurrent.futures as cf
import csv
import os
import random
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import (EM_DATACENTER, EM_HEADERS, OUT, RAW, JsonlGzWriter, done_codes,
                            http_get_json, log)

THREADS = 6
RAW_PATH = os.path.join(RAW, "financials.jsonl.gz")

REPORTS = [
    ("balance", "RPT_F10_FINANCE_GBALANCE", "SECUCODE", "REPORT_DATE"),
    ("income", "RPT_F10_FINANCE_GINCOME", "SECUCODE", "REPORT_DATE"),
    ("cashflow", "RPT_F10_FINANCE_GCASHFLOW", "SECUCODE", "REPORT_DATE"),
    ("indicators", "RPT_LICO_FN_CPD", "SECURITY_CODE", "REPORTDATE"),
]


def load_constituents():
    with open(os.path.join(OUT, "399101_constituents.csv"), encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f)]


def fetch_report(report_name, flt_col, flt_val, sort_col):
    rows, page = [], 1
    while True:
        params = {
            "reportName": report_name,
            "columns": "ALL",
            "filter": f'({flt_col}="{flt_val}")',
            "pageSize": "500",
            "pageNumber": str(page),
            "sortColumns": sort_col,
            "sortTypes": "1",
        }
        d = http_get_json(EM_DATACENTER, headers=EM_HEADERS, params=params, timeout=40)
        res = d.get("result")
        if not res:
            break
        rows.extend(res.get("data") or [])
        if page >= int(res.get("pages") or 1):
            break
        page += 1
    return rows


def fetch_one(rec):
    code = rec["stock_code"]
    secucode = code + ".SZ"
    out = {"code": code, "name": rec["stock_name"]}
    for key, rn, col, sort in REPORTS:
        val = secucode if col == "SECUCODE" else code
        try:
            out[key] = fetch_report(rn, col, val, sort)
        except Exception as e:  # noqa: BLE001
            out[key] = []
            out.setdefault("_errors", []).append(f"{key}: {e!r}")
    out["_counts"] = {k: len(out[k]) for k in ("balance", "income", "cashflow", "indicators")}
    return out


def main():
    recs = load_constituents()
    done = done_codes(RAW_PATH)
    todo = [r for r in recs if r["stock_code"] not in done]
    log("financials: total=%d done=%d todo=%d", len(recs), len(done), len(todo))
    if not todo:
        return

    writer = JsonlGzWriter(RAW_PATH)
    failures = []
    lock = threading.Lock()
    n_done = [0]
    t_start = time.time()

    def worker(rec):
        try:
            time.sleep(random.random() * 0.3)
            obj = fetch_one(rec)
            writer.write(obj)
            with lock:
                n_done[0] += 1
                if n_done[0] % 25 == 0 or n_done[0] == len(todo):
                    el = time.time() - t_start
                    log("financials progress %d/%d (%.0f%%) elapsed=%.0fs eta=%.0fs",
                        n_done[0], len(todo), 100.0 * n_done[0] / len(todo), el,
                        el / n_done[0] * (len(todo) - n_done[0]))
        except Exception as e:  # noqa: BLE001
            with lock:
                failures.append((rec["stock_code"], repr(e)))
            log("FAIL %s %s: %s", rec["stock_code"], rec["stock_name"], e)

    with cf.ThreadPoolExecutor(max_workers=THREADS) as ex:
        list(ex.map(worker, todo))
    writer.close()
    log("financials finished: ok=%d fail=%d in %.0fs", n_done[0], len(failures),
        time.time() - t_start)
    if failures:
        with open(os.path.join(RAW, "financials_failures.txt"), "w", encoding="utf-8") as f:
            for c, e in failures:
                f.write(c + "\t" + e + "\n")


if __name__ == "__main__":
    main()
