# -*- coding: utf-8 -*-
"""Step 5: 由原始落地数据构建 parquet 数据集 + QC.

输出
----
399101/399101_kline.parquet          指数日K (不复权, 2005-06-08 ~ 今)
399101/399101_stocks_kline.parquet   全部成分股日K (不复权 + 前/后复权)
399101/financials/399101_*.parquet   全部成分股历史财报 (资产负债表/利润表/现金流量表/主要指标)
399101/399101_trade_calendar.csv     交易日历 (由指数日K推导)
"""
import csv
import datetime as dt
import json
import os
import sys

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import OUT, RAW, log, read_jsonl_gz, save_json

FIN_DIR = os.path.join(OUT, "financials")
os.makedirs(FIN_DIR, exist_ok=True)

DATE_COLS = {"REPORT_DATE", "NOTICE_DATE", "UPDATE_DATE", "REPORTDATE", "EITIME",
             "TRADE_DATE", "FIRST_DAY", "BILL_DATE", "SITDATE", "PUBLISH_DATE",
             "ACCOUNT_DATE", "ORI_REPORT_DATE"}


def _d(s):
    if not s:
        return None
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _f(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ index
def build_index():
    rows = []
    with open(os.path.join(RAW, "index_kline_sina.jsonl"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    rows.sort(key=lambda r: r["trade_date"])
    # 去重
    dedup = {}
    for r in rows:
        dedup[r["trade_date"]] = r
    rows = [dedup[k] for k in sorted(dedup)]

    dates, o, h, l, c, v, pct, amp = [], [], [], [], [], [], [], []
    prev = None
    for r in rows:
        d = dt.date.fromisoformat(r["trade_date"])
        dates.append(d)
        o.append(r["open"]); h.append(r["high"]); l.append(r["low"]); c.append(r["close"])
        v.append(int(round(r["volume"])))
        if prev is not None and prev[4]:
            pct.append(round((r["close"] / prev[4] - 1) * 100, 6))
            amp.append(round((r["high"] - r["low"]) / prev[4] * 100, 6))
        else:
            pct.append(None); amp.append(None)
        prev = (dates[-1], o[-1], h[-1], l[-1], c[-1])

    table = pa.table({
        "trade_date": pa.array(dates, type=pa.date32()),
        "open": pa.array(o, type=pa.float64()),
        "high": pa.array(h, type=pa.float64()),
        "low": pa.array(l, type=pa.float64()),
        "close": pa.array(c, type=pa.float64()),
        "volume": pa.array(v, type=pa.int64()),
        "pct_chg": pa.array(pct, type=pa.float64()),
        "amplitude": pa.array(amp, type=pa.float64()),
    })
    path = os.path.join(OUT, "399101_kline.parquet")
    pq.write_table(table, path, compression="zstd")
    log("index parquet: %d rows -> %s (%.1f KB)", table.num_rows, path,
        os.path.getsize(path) / 1024)

    # 交易日历
    cal = os.path.join(OUT, "399101_trade_calendar.csv")
    with open(cal, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trade_date"])
        for d in dates:
            w.writerow([d.isoformat()])
    return {"rows": table.num_rows, "start": dates[0].isoformat(), "end": dates[-1].isoformat()}


# ------------------------------------------------------------------ stocks
STOCK_SCHEMA = pa.schema([
    ("stock_code", pa.string()),
    ("stock_name", pa.string()),
    ("trade_date", pa.date32()),
    ("open", pa.float64()), ("high", pa.float64()), ("low", pa.float64()), ("close", pa.float64()),
    ("volume", pa.int64()),
    ("amount", pa.float64()),
    ("hfq_factor", pa.float64()),
    ("qfq_factor", pa.float64()),
    ("open_hfq", pa.float64()), ("high_hfq", pa.float64()), ("low_hfq", pa.float64()),
    ("close_hfq", pa.float64()),
    ("open_qfq", pa.float64()), ("high_qfq", pa.float64()), ("low_qfq", pa.float64()),
    ("close_qfq", pa.float64()),
    ("pct_chg", pa.float64()),
])


def _factor_lookup(factors, date_str, ptr, cur):
    """factors: ascending [(date_str, f)]; 取 <= date_str 的最后一个事件因子 (ffill).

    cur 为已应用的最新因子, 用于没有新事件时向前填充.
    """
    while ptr < len(factors) and factors[ptr][0] <= date_str:
        cur = factors[ptr][1]
        ptr += 1
    return cur, ptr


def build_stocks():
    path = os.path.join(OUT, "399101_stocks_kline.parquet")
    writer = pq.ParquetWriter(path, STOCK_SCHEMA, compression="zstd")
    stats = {}
    n_total = 0
    buf = {name: [] for name in STOCK_SCHEMA.names}

    def flush():
        nonlocal buf, n_total
        if not buf["stock_code"]:
            return
        writer.write_table(pa.Table.from_pydict(buf, schema=STOCK_SCHEMA))
        n_total += len(buf["stock_code"])
        buf = {name: [] for name in STOCK_SCHEMA.names}

    for rec in read_jsonl_gz(os.path.join(RAW, "stocks_kline.jsonl.gz")):
        code, name = rec["code"], rec.get("name", "")
        bars = rec.get("bars") or []
        if not bars:
            stats[code] = {"bars": 0, "error": "empty"}
            continue
        # 去重 + 按日期排序
        bmap = {}
        for b in bars:
            if len(b) >= 7:
                bmap[b[0]] = b
        bars = [bmap[k] for k in sorted(bmap)]
        hfq_events = [(x[0], x[1]) for x in (rec.get("hfq") or []) if x]
        qfq_events = [(x[0], x[1]) for x in (rec.get("qfq") or []) if x]
        hfq_events.sort(key=lambda x: x[0])
        qfq_events.sort(key=lambda x: x[0])

        ph = pq_ = 0
        hf_cur = qf_cur = 1.0
        prev_qfq_close = None
        for b in bars:
            d, op, hi, lo, cl, vol, amt = b[0], b[1], b[2], b[3], b[4], b[5], b[6]
            hf, ph = _factor_lookup(hfq_events, d, ph, hf_cur)
            hf_cur = hf
            qf, pq_ = _factor_lookup(qfq_events, d, pq_, qf_cur)
            qf_cur = qf
            # 新浪 qfq 因子是"除数" (qfq = raw / qfq_factor), hfq 因子是"乘数" (hfq = raw * hfq_factor)
            pct = None
            qfq_close = cl / qf if qf else None
            if prev_qfq_close and qfq_close:
                pct = round((qfq_close / prev_qfq_close - 1) * 100, 6)
            prev_qfq_close = qfq_close or prev_qfq_close

            buf["stock_code"].append(code)
            buf["stock_name"].append(name)
            buf["trade_date"].append(dt.date.fromisoformat(d))
            buf["open"].append(op); buf["high"].append(hi); buf["low"].append(lo); buf["close"].append(cl)
            buf["volume"].append(int(round(vol)))
            buf["amount"].append(amt)
            buf["hfq_factor"].append(hf); buf["qfq_factor"].append(qf)
            buf["open_hfq"].append(op * hf); buf["high_hfq"].append(hi * hf)
            buf["low_hfq"].append(lo * hf); buf["close_hfq"].append(cl * hf)
            buf["open_qfq"].append(op / qf if qf else None); buf["high_qfq"].append(hi / qf if qf else None)
            buf["low_qfq"].append(lo / qf if qf else None); buf["close_qfq"].append(cl / qf if qf else None)
            buf["pct_chg"].append(pct)
        stats[code] = {"bars": len(bars), "start": bars[0][0], "end": bars[-1][0],
                       "hfq_events": len(hfq_events), "qfq_events": len(qfq_events)}
        if len(buf["stock_code"]) >= 200000:
            flush()
    flush()
    writer.close()
    size = os.path.getsize(path)
    log("stocks parquet: %d rows, %d stocks -> %s (%.1f MB)", n_total, len(stats), path, size / 1e6)
    return {"rows": n_total, "stocks": len(stats), "bytes": size,
            "empty_stocks": [c for c, s in stats.items() if s["bars"] == 0],
            "bars_p50": sorted(s["bars"] for s in stats.values())[len(stats) // 2]}


# ------------------------------------------------------------------ financials
FIN_BASE = ["stock_code", "stock_name", "template", "REPORT_DATE", "REPORTDATE", "REPORT_TYPE",
            "REPORT_DATE_NAME", "DATATYPE", "QDATE", "NOTICE_DATE", "UPDATE_DATE"]
SECTOR_KEYS = ("balance", "income", "cashflow")


def _is_date_col(c):
    if c in ("QDATE", "EITIME", "DATEMMDD"):  # 非 ISO 日期, 保留字符串
        return False
    return c.endswith("_DATE") or c in ("REPORTDATE", "TRADE_DATE")


def _sector_map():
    p = os.path.join(RAW, "financials_sector.jsonl.gz")
    return {r["code"]: r for r in read_jsonl_gz(p)}


def _scan_fin_schema(key, sector):
    """扫描字段集合与类型 (主数据 + 金融行业补充数据)."""
    counts, is_num = {}, {}

    def scan(rows, code_name):
        for r in rows:
            for c, v in r.items():
                if v is None:
                    continue
                counts[c] = counts.get(c, 0) + 1
                if c in ("stock_code", "stock_name", "template") or _is_date_col(c):
                    continue
                ok = isinstance(v, (int, float)) and not isinstance(v, bool)
                is_num[c] = (is_num[c] and ok) if c in is_num else ok

    for rec in read_jsonl_gz(os.path.join(RAW, "financials.jsonl.gz")):
        scan(rec.get(key) or [], rec["code"])
    if sector and key in SECTOR_KEYS:
        for rec in sector.values():
            scan(rec.get(key) or [], rec["code"])

    cols = ["stock_code", "stock_name"]
    if sector and key in SECTOR_KEYS:
        cols.append("template")
    cols += [c for c in FIN_BASE if c not in cols and counts.get(c, 0) > 0]
    cols += [c for c in counts if c not in FIN_BASE and counts[c] > 0]
    types = {}
    for c in cols:
        if c in ("stock_code", "stock_name", "template") or not is_num.get(c, False) \
                and not _is_date_col(c):
            types[c] = pa.string()
        elif _is_date_col(c):
            types[c] = pa.date32()
        else:
            types[c] = pa.float64()
    for c in cols:
        if _is_date_col(c):
            types[c] = pa.date32()
    return cols, types


def _build_statement(key, out_name):
    sector = _sector_map() if key in SECTOR_KEYS else {}
    cols, types = _scan_fin_schema(key, sector)
    if not cols:
        log("financials %s: EMPTY", key)
        return None
    schema = pa.schema([(c, types[c]) for c in cols])
    log("financials %s: cols=%d", key, len(cols))

    chunks = []
    buf = {c: [] for c in cols}

    def conv(c, v):
        if c in ("stock_code", "stock_name", "template"):
            return v
        if v is None:
            return None
        if types[c] == pa.date32():
            return _d(v)
        if types[c] == pa.float64():
            return _f(v)
        return str(v)

    def flush():
        nonlocal buf
        if not buf[cols[0]]:
            return
        chunks.append(pa.Table.from_pydict(buf, schema=schema))
        buf = {c: [] for c in cols}

    for rec in read_jsonl_gz(os.path.join(RAW, "financials.jsonl.gz")):
        code, name = rec["code"], rec.get("name", "")
        tpl = "通用"
        rows = rec.get(key) or []
        if code in sector and sector[code].get(key):
            rows = sector[code][key]
            tpl = sector[code].get("template", "行业")
        for r in rows:
            for c in cols:
                if c == "stock_code":
                    buf[c].append(code)
                elif c == "stock_name":
                    buf[c].append(name)
                elif c == "template":
                    buf[c].append(tpl)
                else:
                    buf[c].append(conv(c, r.get(c)))
        if len(buf[cols[0]]) >= 5000:
            flush()
    flush()

    table = pa.concat_tables(chunks)
    sort_col = "REPORT_DATE" if "REPORT_DATE" in table.column_names else "REPORTDATE"
    table = table.take(pc.sort_indices(table, sort_keys=[("stock_code", "ascending"),
                                                         (sort_col, "ascending")]))
    path = os.path.join(FIN_DIR, out_name)
    pq.write_table(table, path, compression="zstd")
    dvals = [x for x in table[sort_col].to_pylist() if x]
    log("financials %s -> %s rows=%d cols=%d stocks=%d size=%.1f MB", key, path,
        table.num_rows, len(table.column_names), len(set(table["stock_code"].to_pylist())),
        os.path.getsize(path) / 1e6)
    return {"rows": table.num_rows, "cols": len(table.column_names),
            "stocks": len(set(table["stock_code"].to_pylist())),
            "start": str(min(dvals)), "end": str(max(dvals)),
            "periods": len(set(dvals)), "file": out_name}


def build_financials():
    out = {}
    for key, fname in (("balance", "399101_balance_sheet.parquet"),
                       ("income", "399101_income_statement.parquet"),
                       ("cashflow", "399101_cashflow_statement.parquet"),
                       ("indicators", "399101_key_indicators.parquet")):
        s = _build_statement(key, fname)
        if s:
            out[key] = s
    return out


def main():
    os.chdir(OUT)
    import time
    only = set(sys.argv[1:]) or {"index", "stocks", "financials"}
    t0 = time.time()
    results = {}
    if "index" in only:
        results["index"] = build_index()
    if "stocks" in only:
        results["stocks"] = build_stocks()
    log("index+stocks built in %.0fs", time.time() - t0)
    if "financials" in only:
        results["financials"] = build_financials()
    # 合并历史 summary
    summ_path = os.path.join(RAW, "build_summary.json")
    old = {}
    if os.path.exists(summ_path):
        try:
            old = json.load(open(summ_path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            old = {}
    old.update(results)
    save_json(summ_path, old)
    log("build done: %s", json.dumps(results, ensure_ascii=False)[:2500])


if __name__ == "__main__":
    main()