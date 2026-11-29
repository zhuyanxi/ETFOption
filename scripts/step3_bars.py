# -*- coding: utf-8 -*-
"""Step 3: download the full daily K-line history of every 510050 option contract.

Source: Sina  https://stock.finance.sina.com.cn/futures/api/jsonp_v2.php//StockOptionDaylineService.getSymbolInfo?symbol=CON_OP_<id>
This endpoint still serves expired/adjusted contracts, which Eastmoney and
most other free vendors have purged.

Outputs
-------
raw/option_bars.jsonl   one line per contract: {"id","n","bars":[[date,o,h,l,c,v],...]}
raw/option_bars.csv.gz  flat table (security_id,trade_date,open,high,low,close,volume)
"""
import csv
import gzip
import json
import os
import random
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import (RAW, SINA_HEADERS, make_session, log, read_jsonl, JsonlWriter)

SINA_URL = ("https://stock.finance.sina.com.cn/futures/api/jsonp_v2.php//"
            "StockOptionDaylineService.getSymbolInfo")
OUT_JSONL = os.path.join(RAW, "option_bars.jsonl")
OUT_CSV = os.path.join(RAW, "option_bars.csv.gz")


def parse_body(text):
    i = text.find("(")
    j = text.rfind(")")
    if i < 0 or j < 0 or j <= i:
        return None
    try:
        return json.loads(text[i + 1:j])
    except json.JSONDecodeError:
        return None


def fetch_bars(sess, sid):
    for attempt in range(5):
        try:
            r = sess.get(SINA_URL, params={"symbol": f"CON_OP_{sid}"},
                         headers=SINA_HEADERS, timeout=20)
            if r.status_code != 200:
                raise RuntimeError(f"http {r.status_code}")
            data = parse_body(r.text)
            if data is None:
                raise RuntimeError("bad payload")
            bars, seen = [], set()
            dup = 0
            for b in data:
                d = b.get("d")
                if not d or d in seen:
                    if d:
                        dup += 1
                    continue
                seen.add(d)
                try:
                    bars.append([d, float(b["o"]), float(b["h"]), float(b["l"]),
                                 float(b["c"]), float(b["v"])])
                except (KeyError, TypeError, ValueError):
                    continue
            bars.sort(key=lambda x: x[0])
            return {"id": sid, "n": len(bars), "dup": dup, "bars": bars}
        except Exception as e:  # noqa: BLE001
            if attempt == 4:
                return {"id": sid, "error": str(e)}
            time.sleep(0.5 * (attempt + 1) + random.random() * 0.4)
    return {"id": sid, "error": "unreachable"}


def load_contracts():
    path = os.path.join(RAW, "option_contracts.csv")
    with open(path, encoding="utf-8") as f:
        return {r["security_id"]: (r["list_date"], r["expiry_date"])
                for r in csv.DictReader(f)}


def trading_calendar():
    path = os.path.join(RAW, "etf_510050_daily.csv")
    with open(path, encoding="utf-8") as f:
        return {r["trade_date"] for r in csv.DictReader(f)}


def main():
    contracts = load_contracts()
    ids = list(contracts)
    calendar = trading_calendar()
    done = {r["id"] for r in read_jsonl(OUT_JSONL) if "error" not in r}
    todo = [i for i in ids if i not in done]
    log.info("contracts=%d done=%d todo=%d", len(ids), len(done), len(todo))

    sess = make_session(pool=16)
    writer = JsonlWriter(OUT_JSONL, flush_every=40)
    errors = []
    if todo:
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(fetch_bars, sess, i): i for i in todo}
            n = 0
            for fut in as_completed(futs):
                r = fut.result()
                n += 1
                if "error" in r:
                    errors.append(r)
                    if len(errors) < 30:
                        log.warning("FAILED %s: %s", r["id"], r["error"])
                else:
                    writer.write(r)
                if n % 500 == 0:
                    log.info("progress %d/%d (%.1f%%)", n, len(todo), 100 * n / len(todo))
    writer.close()
    log.info("fetch done, errors=%d", len(errors))

    # ---------------- flatten ----------------
    rows = [r for r in read_jsonl(OUT_JSONL) if "error" not in r]
    n_bars = sum(r["n"] for r in rows)
    empty = [r["id"] for r in rows if r["n"] == 0]
    log.info("contracts with data=%d, empty=%d, total bars=%d",
             len(rows) - len(empty), len(empty), n_bars)

    bad = 0
    off_calendar = 0
    off_life = 0
    flags = Counter()
    with gzip.open(OUT_CSV, "wt", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["security_id", "trade_date", "open", "high", "low", "close", "volume", "qc_flag"])
        for r in sorted(rows, key=lambda x: x["id"]):
            life = contracts[r["id"]]
            for d, o, h, l, c, v in r["bars"]:
                # Sina fabricates duplicate bars on CN holidays (e.g. 2016-10-03..07,
                # a copy of the previous session with close=0) ...
                if d not in calendar:
                    off_calendar += 1
                    continue
                # ... and keeps emitting stale quotes for already delisted contracts
                # (constant tick-size prices with a drifting close), so anything
                # outside the official listing window is not this contract's data.
                if d < life[0] or d > life[1]:
                    off_life += 1
                    continue
                flag = ""
                if c <= 0:
                    flag = "close_missing"
                elif h < l:
                    flag = "high_lt_low"
                elif h < max(o, c):
                    flag = "high_below_close"
                elif l > min(o, c):
                    flag = "low_above_close"
                flags[flag or "ok"] += 1
                close_val = c if c > 0 else ""
                if flag and flag != "close_missing":
                    bad += 1
                w.writerow([r["id"], d, o, h, l, close_val, v, flag])
    log.info("wrote %s; flags=%s", OUT_CSV, dict(flags))
    log.info("dropped bars: off-calendar=%d, outside listing window=%d", off_calendar, off_life)
    json.dump({"n_contracts": len(rows), "n_bars": n_bars, "empty_contracts": empty,
               "errors": errors, "bad_close_bars": bad, "off_calendar_bars": off_calendar,
               "off_life_bars": off_life, "qc_flags": dict(flags)},
              open(os.path.join(RAW, "step3_summary.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
