# -*- coding: utf-8 -*-
"""Step 1: 510050 ETF daily bars (raw / hfq / qfq) + dividend & split history.

Sources
-------
* Eastmoney push2his kline API  (secid=1.510050) for OHLCV, three fqt values
* 天天基金 f10 分红送配 page      for the dividend / split table
"""
import csv
import json
import os
import re
import html as H

import requests

from common import RAW, SSE_HEADERS, EM_HEADERS, make_session, get_json, log

EM_KLINE = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
FHSP_URL = "https://fundf10.eastmoney.com/fhsp_510050.html"
FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"


def fetch_klines(sess):
    out = {}
    for fqt in (0, 1, 2):
        params = {
            "secid": "1.510050",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": FIELDS2,
            "klt": "101",
            "fqt": str(fqt),
            "beg": "0",
            "end": "20500101",
            "lmt": "1000000",
        }
        j = get_json(sess, EM_KLINE, params, EM_HEADERS, timeout=30)
        data = j.get("data")
        if not data or not data.get("klines"):
            raise RuntimeError(f"eastmoney kline empty for fqt={fqt}: {j}")
        out[fqt] = data["klines"]
        log.info("eastmoney fqt=%s %s: %d bars", fqt, data.get("name"), len(data["klines"]))
    return out


def fetch_dividends():
    r = requests.get(FHSP_URL, headers={**EM_HEADERS, "Referer": "https://fundf10.eastmoney.com/"},
                     timeout=30)
    r.encoding = "utf-8"
    doc = r.text
    divs, splits = [], []

    def table_rows(cls):
        m = re.search(r"<table[^>]*class=['\"]([^'\"]*" + cls + r"[^'\"]*)['\"][^>]*>(.*?)</table>",
                      doc, re.S)
        if not m:
            return []
        rows = []
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(2), re.S):
            cells = [H.unescape(re.sub(r"<[^>]+>", "", c)).replace("\r", " ").replace("\n", " ").strip()
                     for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
            if cells:
                rows.append(cells)
        return rows

    for row in table_rows("cfxq"):
        if len(row) < 5 or not row[1][:4].isdigit():
            continue
        nums = re.findall(r"([0-9]+\.[0-9]+)", row[3])
        cash10 = float(nums[-1]) if nums else None
        divs.append({
            "year": int(row[0].replace("年", "")),
            "record_date": row[1],
            "ex_date": row[2],
            "cash_per_10": cash10,
            "pay_date": row[4],
            "raw_row": " | ".join(row),
        })

    for row in table_rows("fhxq"):
        if len(row) < 4 or not row[1][:4].isdigit():
            continue
        splits.append({
            "year": int(row[0].replace("年", "")),
            "split_date": row[1],
            "split_type": row[2],
            "split_ratio": row[3],
            "raw_row": " | ".join(row),
        })

    log.info("dividends parsed: %d, splits parsed: %d", len(divs), len(splits))
    return divs, splits


def build_bars(klines):
    """Merge fqt=0 (raw), fqt=1 (em qfq), fqt=2 (em hfq) into one list of dicts."""
    k0 = [x.split(",") for x in klines[0]]
    k1 = [x.split(",") for x in klines[1]]
    k2 = [x.split(",") for x in klines[2]]
    assert len(k0) == len(k1) == len(k2), "kline length mismatch"
    bars = []
    for a, b, c in zip(k0, k1, k2):
        assert a[0] == b[0] == c[0], "kline date mismatch"
        bars.append({
            "trade_date": a[0],
            "open": float(a[1]), "close": float(a[2]),
            "high": float(a[3]), "low": float(a[4]),
            "volume": int(float(a[5])), "amount": float(a[6]),
            "amplitude": float(a[7]) if a[7] else None,
            "pct_chg": float(a[8]) if a[8] else None,
            "change": float(a[9]) if a[9] else None,
            "turnover": float(a[10]) if a[10] else None,
            "close_em_qfq": float(b[2]), "open_em_qfq": float(b[1]),
            "high_em_qfq": float(b[3]), "low_em_qfq": float(b[4]),
            "close_em_hfq": float(c[2]), "open_em_hfq": float(c[1]),
            "high_em_hfq": float(c[3]), "low_em_hfq": float(c[4]),
        })
    return bars


def main():
    sess = make_session()
    kl = fetch_klines(sess)
    divs, splits = fetch_dividends()
    bars = build_bars(kl)

    # ---- adjustment factor ---------------------------------
    # Authoritative factor is rebuilt from the dividend table only:
    #   factor_t = factor_{t-1} * P_{t-1} / (P_{t-1} - cash_div_t)   on each ex-date
    # (the 2005-02-04 1:1.1838 share conversion happened before the ETF was listed
    #  and therefore needs no adjustment inside the price history)
    ex = {d["ex_date"]: d["cash_per_10"] / 10.0 for d in divs if d["cash_per_10"]}
    f = 1.0
    prev_close = None
    for b in bars:
        if b["trade_date"] in ex and prev_close:
            div = ex[b["trade_date"]]
            f *= prev_close / (prev_close - div)
            log.info("adjust on %s: dividend=%.4f prev_close=%.3f factor -> %.8f",
                     b["trade_date"], div, prev_close, f)
        b["adj_factor"] = round(f, 8)
        prev_close = b["close"]

    # cross-check against eastmoney's own hfq series (rounded to 3 decimals -> noisy)
    diffs = sorted(abs(b["close_em_hfq"] / b["close"] - b["adj_factor"]) / b["adj_factor"]
                   for b in bars if b["close"])
    log.info("factor em-vs-calc: median=%.5f p99=%.5f max=%.5f  (em_hfq is rounded to 0.001)",
             diffs[len(diffs) // 2], diffs[int(len(diffs) * 0.99)], diffs[-1])
    log.info("final factor: calc=%.6f  em_implied=%.6f",
             bars[-1]["adj_factor"], bars[-1]["close_em_hfq"] / bars[-1]["close"])

    # qfq base: newest bar keeps its raw price
    qfq_ratio = 1.0 / bars[-1]["adj_factor"]

    # additive (subtraction-style) adjustment, the 东财/通达信 convention:
    #   qfq_add_t = raw_t - sum(div after t) ;  cum_dividend_t = sum(div with ex_date <= t)
    total_div = round(sum(d["cash_per_10"] / 10.0 for d in divs
                          if d["cash_per_10"] and d["ex_date"] <= bars[-1]["trade_date"]), 6)
    run = 0.0
    for b in bars:
        for d in divs:
            if d["cash_per_10"] and d["ex_date"] == b["trade_date"]:
                run += d["cash_per_10"] / 10.0
        b["cum_dividend"] = round(run, 6)
        future = round(total_div - run, 6)

        b["open_hfq"] = round(b["open"] * b["adj_factor"], 6)
        b["high_hfq"] = round(b["high"] * b["adj_factor"], 6)
        b["low_hfq"] = round(b["low"] * b["adj_factor"], 6)
        b["close_hfq"] = round(b["close"] * b["adj_factor"], 6)
        b["open_qfq"] = round(b["open_hfq"] * qfq_ratio, 6)
        b["high_qfq"] = round(b["high_hfq"] * qfq_ratio, 6)
        b["low_qfq"] = round(b["low_hfq"] * qfq_ratio, 6)
        b["close_qfq"] = round(b["close_hfq"] * qfq_ratio, 6)
        b["open_adj"] = round(b["open"] - future, 6)
        b["high_adj"] = round(b["high"] - future, 6)
        b["low_adj"] = round(b["low"] - future, 6)
        b["close_adj"] = round(b["close"] - future, 6)
        b.pop("close_em_qfq"); b.pop("open_em_qfq"); b.pop("high_em_qfq"); b.pop("low_em_qfq")
        b.pop("close_em_hfq"); b.pop("open_em_hfq"); b.pop("high_em_hfq"); b.pop("low_em_hfq")

    log.info("total cash dividend in history: %.4f /share", total_div)

    # pre_close (raw previous close)
    prev = None
    for b in bars:
        b["pre_close"] = prev
        prev = b["close"]

    cols = ["trade_date", "open", "high", "low", "close", "pre_close", "volume", "amount",
            "pct_chg", "change", "amplitude", "turnover",
            "adj_factor", "cum_dividend",
            "open_hfq", "high_hfq", "low_hfq", "close_hfq",
            "open_qfq", "high_qfq", "low_qfq", "close_qfq",
            "open_adj", "high_adj", "low_adj", "close_adj"]
    out = os.path.join(RAW, "etf_510050_daily.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(bars)
    log.info("wrote %s (%d rows)", out, len(bars))

    json.dump({"dividends": divs, "splits": splits, "fetched_at": __import__("datetime").datetime.now().isoformat()},
              open(os.path.join(RAW, "etf_510050_dividend.json"), "w"), ensure_ascii=False, indent=2)
    log.info("wrote dividend json: %d dividends, %d splits", len(divs), len(splits))

    print("last bar:", bars[-1]["trade_date"], "close", bars[-1]["close"],
          "hfq", bars[-1]["close_hfq"], "qfq", bars[-1]["close_qfq"],
          "qfq_ratio", round(qfq_ratio, 6), "factor", bars[-1]["adj_factor"])
    print("first bar:", bars[0]["trade_date"], "close", bars[0]["close"],
          "hfq", bars[0]["close_hfq"], "qfq", bars[0]["close_qfq"])


if __name__ == "__main__":
    main()
