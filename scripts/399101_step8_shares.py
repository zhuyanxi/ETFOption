# -*- coding: utf-8 -*-
"""Step 8: 抓取 399101 成分股的历史流通股本 (新浪 StockService.getAmountBySymbol).

用于计算历史流通市值 (小市值因子). 输出:
  399101/stocks_float_shares.parquet   (stock_code, change_date, float_shares[股])
  399101/_raw/float_shares.jsonl.gz    (原始落地)
"""
import concurrent.futures as cf
import gzip
import json
import os
import random
import sys
import threading
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import OUT, RAW, SINA_HEADERS, log

THREADS = 8
URL = ("https://stock.finance.sina.com.cn/stock/api/jsonp.php/"
       "var%20KKE_ShareAmount_{sym}=/StockService.getAmountBySymbol?_=20&symbol={sym}")
OUT_PATH = os.path.join(OUT, "stocks_float_shares.parquet")
RAW_PATH = os.path.join(RAW, "float_shares.jsonl.gz")


def http_text(url, timeout=25, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=SINA_HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.3 * (i + 1) + random.random() * 0.3)
    raise last  # type: ignore[misc]


def load_constituents():
    import csv
    with open(os.path.join(OUT, "399101_constituents.csv"), encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f)]


def fetch_one(rec):
    code = rec["stock_code"]
    sym = "sz" + code
    txt = http_text(URL.format(sym=sym))
    arr = json.loads(txt[txt.find("["):txt.rfind("]") + 1])
    rows = []
    for x in arr:
        d = str(x.get("date", ""))[:10]
        a = x.get("amount")
        if not d or a is None:
            continue
        rows.append([d, round(float(a) * 10000.0, 2)])  # 万股 -> 股
    rows.sort(key=lambda r: r[0])
    return {"code": code, "name": rec["stock_name"], "shares": rows}


def main():
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    recs = load_constituents()
    # 断点续传
    done = set()
    if os.path.exists(RAW_PATH):
        with gzip.open(RAW_PATH, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    done.add(json.loads(line)["code"])
    todo = [r for r in recs if r["stock_code"] not in done]
    log("float shares: total=%d done=%d todo=%d", len(recs), len(done), len(todo))

    writer = None
    if todo:
        writer = gzip.open(RAW_PATH, "at", encoding="utf-8")
    fails = []
    lock = threading.Lock()
    n = [0]
    t0 = time.time()

    def work(rec):
        try:
            time.sleep(random.random() * 0.15)
            obj = fetch_one(rec)
            with lock:
                writer.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
                writer.flush()
                n[0] += 1
                if n[0] % 50 == 0:
                    log("float shares progress %d/%d elapsed=%.0fs", n[0], len(todo),
                        time.time() - t0)
        except Exception as e:  # noqa: BLE001
            with lock:
                fails.append((rec["stock_code"], repr(e)))
            log("FAIL %s %s", rec["stock_code"], e)

    with cf.ThreadPoolExecutor(max_workers=THREADS) as ex:
        list(ex.map(work, todo))
    if writer:
        writer.close()
    log("float shares finished: ok=%d fail=%d in %.0fs", n[0], len(fails), time.time() - t0)

    # 汇总为 parquet
    codes, dates, shares = [], [], []
    with gzip.open(RAW_PATH, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            o = json.loads(line)
            for d, s in o.get("shares") or []:
                codes.append(o["code"])
                dates.append(d)
                shares.append(s)
    table = pa.table({
        "stock_code": pa.array(codes, type=pa.string()),
        "change_date": pa.array(dates, type=pa.string()),
        "float_shares": pa.array(shares, type=pa.float64()),
    })
    df = table.to_pandas()
    df["change_date"] = pd.to_datetime(df["change_date"])
    df = df.sort_values(["stock_code", "change_date"]).drop_duplicates(
        ["stock_code", "change_date"], keep="last").reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), OUT_PATH, compression="zstd")
    log("float shares parquet: %d rows, %d stocks -> %s", len(df), df.stock_code.nunique(), OUT_PATH)


if __name__ == "__main__":
    main()
