# -*- coding: utf-8 -*-
"""Step 4b: 补抓金融行业成分股 (银行/证券/期货) 的专属财务报表模板.

东方财富 F10 的通用模板 (RPT_F10_FINANCE_G*) 不含银行/证券公司的资产负债表与现金流量表,
需改用行业模板:
  银行: BBALANCE / BINCOME / BCASHFLOW
  证券: SBALANCE / SINCOME / SCASHFLOW
输出: 399101/_raw/financials_sector.jsonl.gz  (仅 16 只金融股)
"""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import (EM_DATACENTER, EM_HEADERS, OUT, RAW, http_get_json, log,
                            read_jsonl_gz)

SECTOR_URLS = ["https://datacenter-web.eastmoney.com/api/data/v1/get"]
STATEMENTS = ("balance", "income", "cashflow")
CANDIDATES = {
    ("银行", "balance"): "RPT_F10_FINANCE_BBALANCE",
    ("银行", "income"): "RPT_F10_FINANCE_BINCOME",
    ("银行", "cashflow"): "RPT_F10_FINANCE_BCASHFLOW",
    ("证券", "balance"): "RPT_F10_FINANCE_SBALANCE",
    ("证券", "income"): "RPT_F10_FINANCE_SINCOME",
    ("证券", "cashflow"): "RPT_F10_FINANCE_SCASHFLOW",
}


def fetch_report(report_name, secucode, sort_col="REPORT_DATE"):
    rows, page = [], 1
    while True:
        params = {
            "reportName": report_name,
            "columns": "ALL",
            "filter": f'(SECUCODE="{secucode}")',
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


def main():
    # 找出通用模板缺资产负债表的成分股
    need = []
    for rec in read_jsonl_gz(os.path.join(RAW, "financials.jsonl.gz")):
        if not (rec.get("balance") or []) or not (rec.get("cashflow") or []):
            need.append(rec["code"])
    need = sorted(set(need))
    log("sector financials: %d stocks need sector template: %s", len(need), need)

    out_path = os.path.join(RAW, "financials_sector.jsonl.gz")
    with gzip.open(out_path, "wt", encoding="utf-8") as f:
        for code in need:
            secucode = code + ".SZ"
            # 判定银行 or 证券
            template = None
            for tpl, (rn_balance) in (("银行", CANDIDATES[("银行", "balance")]),
                                      ("证券", CANDIDATES[("证券", "balance")])):
                rows = fetch_report(rn_balance, secucode)
                if rows:
                    template = tpl
                    first = {"balance": rows}
                    break
            if template is None:
                log("FAIL %s: 无法确定行业模板", code)
                continue
            rec = {"code": code, "template": template, **first}
            ok = True
            for st in STATEMENTS[1:]:
                rows = fetch_report(CANDIDATES[(template, st)], secucode)
                rec[st] = rows
                if not rows:
                    ok = False
            rec["_counts"] = {st: len(rec.get(st) or []) for st in STATEMENTS}
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            log("sector %s %s: %s rows=%s ok=%s", code, template, rec["_counts"],
                len(rec["balance"]), ok)

    with open(os.path.join(RAW, "financials_sector_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"stocks": len(need), "note": "银行=B* 证券=S* 行业专属报表模板",
                   "source": "东财 datacenter RPT_F10_FINANCE_[BS]*"}, f, ensure_ascii=False, indent=1)
    log("sector financials saved: %s", out_path)


if __name__ == "__main__":
    main()
