# -*- coding: utf-8 -*-
"""Step 3: 下载 399101 全部 956 只成分股的全部历史日K + 复权因子。

数据源
- 新浪 KLC 历史接口 : 不复权开高低收 / 成交量(股) / 成交额(元), 覆盖上市首日至今
- 新浪 hfq.js / qfq.js : 后复权 / 前复权因子 (累计乘数)
"""
import concurrent.futures as cf
import csv
import os
import random
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import (OUT, RAW, SINA_HEADERS, SINA_STOCK_KLC, SINA_HFQ, SINA_QFQ,
                            JsonlGzWriter, decode_sina_factor, decode_sina_klc, done_codes,
                            http_get_text, log)

THREADS = 6
RAW_PATH = os.path.join(RAW, "stocks_kline.jsonl.gz")


def load_constituents():
    with open(os.path.join(OUT, "399101_constituents.csv"), encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f)]


def _factors(text):
    d = decode_sina_factor(text)
    arr = []
    for x in d.get("data") or []:
        try:
            arr.append([x["d"], float(x["f"])])
        except Exception:  # noqa: BLE001
            continue
    arr.sort(key=lambda x: x[0])
    return arr


def fetch_one(rec):
    code, name = rec["stock_code"], rec["stock_name"]
    sym = "sz" + code
    t0 = time.time()
    txt = http_get_text(SINA_STOCK_KLC.format(sym=sym), headers=SINA_HEADERS, timeout=40)
    klc = decode_sina_klc(txt)
    bars = []
    for r in klc:
        bars.append([
            r["date"][:10],
            float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]),
            float(r["volume"]), float(r.get("amount") or 0.0),
        ])
    bars.sort(key=lambda x: x[0])
    hfq = _factors(http_get_text(SINA_HFQ.format(sym=sym), headers=SINA_HEADERS, timeout=30))
    qfq = _factors(http_get_text(SINA_QFQ.format(sym=sym), headers=SINA_HEADERS, timeout=30))
    return {
        "code": code, "name": name, "bars": bars, "hfq": hfq, "qfq": qfq,
        "_secs": round(time.time() - t0, 2),
    }


def main():
    recs = load_constituents()
    done = done_codes(RAW_PATH)
    todo = [r for r in recs if r["stock_code"] not in done]
    log("stocks kline: total=%d done=%d todo=%d", len(recs), len(done), len(todo))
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
                    log("stocks kline progress %d/%d (%.0f%%) elapsed=%.0fs eta=%.0fs",
                        n_done[0], len(todo), 100.0 * n_done[0] / len(todo), el,
                        el / n_done[0] * (len(todo) - n_done[0]))
        except Exception as e:  # noqa: BLE001
            with lock:
                failures.append((rec["stock_code"], repr(e)))
            log("FAIL %s %s: %s", rec["stock_code"], rec["stock_name"], e)

    with cf.ThreadPoolExecutor(max_workers=THREADS) as ex:
        list(ex.map(worker, todo))
    writer.close()
    log("stocks kline finished: ok=%d fail=%d in %.0fs", n_done[0], len(failures),
        time.time() - t_start)
    if failures:
        with open(os.path.join(RAW, "stocks_kline_failures.txt"), "w", encoding="utf-8") as f:
            for c, e in failures:
                f.write(c + "\t" + e + "\n")


if __name__ == "__main__":
    main()
