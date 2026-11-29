# -*- coding: utf-8 -*-
"""Step 2: enumerate every 510050 option contract that ever traded.

For every trading day since the 2015-02-09 launch we pull SSE's official
per-contract risk-indicator table (query.sse.com.cn commonQuery,
sqlId=SSE_ZQPZ_YSP_GGQQZSXT_YSHQ_QQFXZB_DATE_L).  Each row carries
SECURITY_ID / CONTRACT_ID / CONTRACT_SYMBOL / CALL_OR_PUT, so scanning all
trading days reconstructs the full historical contract universe, including
adjusted (A/B suffix) contracts that no vendor keeps any more.

Notes discovered while validating:
* a dividend adjustment keeps the same SECURITY_ID but rewrites CONTRACT_ID
  (M -> A) and the strike (e.g. 510050P2606M03600 3.600 -> 510050P2606A03600 3.507);
  on the ex-date the short name is prefixed with "XD";
* SSE does not publish the risk-indicator table on the expiry day itself, so
  last_risk_date is the trading day *before* expiry_date;
* expiry_date is derived from the rule "4th Wednesday of the expiry month,
  rolled to the next trading day if that day is not a trading day".

Outputs
-------
raw/contracts_by_date.jsonl   one line per trading day: {"date","n","n510050","meta"}
raw/option_contracts.csv      one row per contract with metadata + listing/expiry dates
"""
import csv
import datetime as dt
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import (RAW, SSE_HEADERS, make_session, get_json, log,
                    read_jsonl, JsonlWriter)

SSE_URL = "http://query.sse.com.cn/commonQuery.do"
SQL_ID = "SSE_ZQPZ_YSP_GGQQZSXT_YSHQ_QQFXZB_DATE_L"
UNDERLYING = "510050"
OUT_BY_DATE = os.path.join(RAW, "contracts_by_date.jsonl")
OUT_CONTRACTS = os.path.join(RAW, "option_contracts.csv")
START_DATE = "2015-02-09"


def trading_days():
    path = os.path.join(RAW, "etf_510050_daily.csv")
    with open(path, encoding="utf-8") as f:
        days = [r["trade_date"] for r in csv.DictReader(f)]
    return [d for d in days if d >= START_DATE]


def fetch_day(sess, date):
    params = {
        "isPagination": "false",
        "trade_date": date.replace("-", ""),
        "sqlId": SQL_ID,
        "contractSymbol": "",
    }
    try:
        j = get_json(sess, SSE_URL, params, SSE_HEADERS, timeout=25)
    except Exception as e:  # noqa: BLE001
        return {"date": date, "error": str(e)}
    rows = j.get("result")
    if rows is None:
        rows = []
    if not isinstance(rows, list):
        return {"date": date, "error": f"unexpected result: {type(rows)}"}
    meta = {}
    for r in rows:
        cid = r.get("CONTRACT_ID") or ""
        if not cid.startswith(UNDERLYING):
            continue
        meta[r.get("SECURITY_ID")] = {
            "contract_id": cid,
            "symbol": r.get("CONTRACT_SYMBOL") or "",
            "type": r.get("CONTRACT_TYPE") or "",
        }
    return {"date": date, "n": len(rows), "n510050": len(meta), "meta": meta}


def parse_strike(symbol, contract_id):
    """行权价 from the short name: 50ETF购12月2650 -> 2.650, 50ETF购1月2214A -> 2.214."""
    m = re.match(r"^(?:XD)?50ETF[购沽](\d{1,2})月(\d+)([A-Z]*)$", symbol or "")
    if m:
        return float(m.group(2)) / 1000.0
    m = re.match(r"^510050[CP]\d{4}[AM](\d{5})$", contract_id or "")
    if m:
        return float(m.group(1)) / 1000.0
    return None


def main():
    days = trading_days()
    log.info("trading days to scan: %d (%s .. %s)", len(days), days[0], days[-1])

    done = {r["date"]: r for r in read_jsonl(OUT_BY_DATE) if "error" not in r}
    todo = [d for d in days if d not in done]
    log.info("already done: %d, todo: %d", len(done), len(todo))

    sess = make_session(pool=16)
    writer = JsonlWriter(OUT_BY_DATE, flush_every=20)
    errors = []

    if todo:
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(fetch_day, sess, d): d for d in todo}
            n = 0
            for fut in as_completed(futs):
                r = fut.result()
                n += 1
                if "error" in r:
                    errors.append(r)
                    log.warning("FAILED %s: %s", r["date"], r["error"])
                else:
                    writer.write(r)
                if n % 400 == 0:
                    log.info("progress %d/%d (%.1f%%)", n, len(todo), 100 * n / len(todo))
    writer.close()
    log.info("scan done, errors=%d", len(errors))

    # ---------------- aggregate ----------------
    rows = [r for r in read_jsonl(OUT_BY_DATE)
            if "error" not in r and r.get("meta") is not None]
    if len(rows) < len(days) * 0.99:
        log.warning("only %d/%d trading days captured", len(rows), len(days))
    rows.sort(key=lambda x: x["date"])
    calendar = [r["date"] for r in rows]
    cal_set = set(calendar)

    # expiry rule: 4th wednesday, rolled forward to the next trading day
    def expiry_by_rule(month):
        y, m = map(int, month.split("-"))
        d = dt.date(y, m, 1)
        d += dt.timedelta(days=(2 - d.weekday()) % 7) + dt.timedelta(days=21)
        if d.isoformat() > calendar[-1]:
            return d.isoformat()
        for _ in range(10):
            if d.isoformat() in cal_set:
                break
            d += dt.timedelta(days=1)
        return d.isoformat()

    agg = {}
    per_day = {}
    for r in rows:
        date = r["date"]
        per_day[date] = r.get("n510050", 0)
        for sid, m in r["meta"].items():
            a = agg.get(sid)
            if a is None:
                agg[sid] = {
                    "security_id": sid,
                    "cid_first": m["contract_id"],
                    "sym_first": m["symbol"],
                    "type": m["type"],
                    "cid_final": m["contract_id"],
                    "sym_final": m["symbol"],
                    "first_date": date,
                    "last_date": date,
                    "n_days": 1,
                    "adjust_date": None,
                }
            else:
                a["n_days"] += 1
                a["last_date"] = date
                if a["adjust_date"] is None and m["contract_id"] != a["cid_first"]:
                    a["adjust_date"] = date
                a["cid_final"] = m["contract_id"]
                a["sym_final"] = m["symbol"]
                # the final name is whichever was seen on the last date; keep the
                # longest as a fallback for out-of-order iteration
                if len(m["symbol"]) > len(a["sym_final"]):
                    a["sym_final"] = m["symbol"]

    out = []
    for sid, a in agg.items():
        cid = a["cid_final"]
        m = re.match(r"^510050([CP])(\d{2})(\d{2})([ABM]?)(\d{5})$", cid)
        month = f"20{m.group(2)}-{m.group(3)}" if m else None
        sym_final = a["sym_final"].replace("XD", "")
        out.append({
            "security_id": sid,
            "contract_id_initial": a["cid_first"],
            "contract_id": cid,
            "symbol_initial": a["sym_first"].replace("XD", ""),
            "symbol": sym_final,
            "type_cn": a["type"],
            "side": "C" if a["type"] == "认购" else ("P" if a["type"] == "认沽" else None),
            "strike_initial": parse_strike(a["sym_first"], a["cid_first"]),
            "strike_after_adjust": parse_strike(sym_final, cid),
            "expiry_month": month,
            "is_adjusted": int(bool(re.search(r"[AB]$", sym_final))),
            "adjust_date": a["adjust_date"] or "",
            "list_date": a["first_date"],
            "expiry_date": expiry_by_rule(month) if month else "",
            "last_risk_date": a["last_date"],
            "n_risk_days": a["n_days"],
        })

    out.sort(key=lambda x: x["security_id"])
    with open(OUT_CONTRACTS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    log.info("contracts: %d", len(out))
    log.info("by side: %s", Counter(x["side"] for x in out))
    log.info("adjusted contracts: %d", sum(x["is_adjusted"] for x in out))
    log.info("contracts with adjust_date: %d", sum(1 for x in out if x["adjust_date"]))
    miss = [x for x in out if not x["strike_initial"]]
    log.info("contracts without parsed strike: %d %s", len(miss), [x["symbol"] for x in miss[:5]])
    zero_days = [d for d, n in per_day.items() if n == 0]
    log.info("trading days with zero 510050 contracts: %d", len(zero_days))
    log.info("expiry month coverage: %s .. %s",
             min(x["expiry_month"] for x in out), max(x["expiry_month"] for x in out))


if __name__ == "__main__":
    main()
