# -*- coding: utf-8 -*-
"""Step 2: 下载 399101 指数全部历史日K (新浪 KLC 全量, 腾讯交叉校验)。"""
import csv
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import (OUT, RAW, SINA_INDEX_KLC, SINA_HEADERS, TX_HEADERS, TX_KLINE,
                            http_get_text, http_get_json, log, decode_sina_klc, save_json)

INDEX_SYMBOL = "sz399101"
TENCENT_YEARS = range(2005, 2027)


def fetch_sina_index():
    txt = http_get_text(SINA_INDEX_KLC.format(sym=INDEX_SYMBOL), headers=SINA_HEADERS,
                        timeout=40, params={"d": "2020_2_4"})
    lst = decode_sina_klc(txt)
    bars = []
    for r in lst:
        bars.append({
            "trade_date": r["date"][:10],
            "open": float(r["open"]),
            "high": float(r["high"]),
            "low": float(r["low"]),
            "close": float(r["close"]),
            "volume": float(r["volume"]),
        })
    bars.sort(key=lambda x: x["trade_date"])
    log("sina index kline: %d bars %s ~ %s", len(bars), bars[0]["trade_date"], bars[-1]["trade_date"])
    return bars


def fetch_tencent_index():
    bars = {}
    for y in TENCENT_YEARS:
        params = {"param": f"{INDEX_SYMBOL},day,{y}-01-01,{y}-12-31,640"}
        try:
            d = http_get_json(TX_KLINE, headers=TX_HEADERS, params=params, timeout=30)
        except Exception as e:  # noqa: BLE001
            log("tencent index year %d failed: %s", y, e)
            continue
        k = (d.get("data") or {}).get(INDEX_SYMBOL) or {}
        arr = k.get("day") or []
        for a in arr:
            # [date, open, close, high, low, volume(手)]
            bars[a[0]] = {
                "trade_date": a[0], "open": float(a[1]), "close": float(a[2]),
                "high": float(a[3]), "low": float(a[4]), "volume_hand": float(a[5]),
            }
    out = [bars[k] for k in sorted(bars)]
    log("tencent index kline: %d bars %s ~ %s", len(out), out[0]["trade_date"], out[-1]["trade_date"])
    return out


def main():
    sina = fetch_sina_index()
    tencent = fetch_tencent_index()

    # 补全新浪个别交易日成交量为 0 的缺陷 (用腾讯成交量, 单位: 手 -> 股)
    t_vol = {b["trade_date"]: b["volume_hand"] for b in tencent}
    patched = []
    for b in sina:
        if not b["volume"] and t_vol.get(b["trade_date"]):
            b["volume"] = round(t_vol[b["trade_date"]] * 100.0, 0)
            patched.append(b["trade_date"])
    if patched:
        log("patched zero-volume days from tencent: %s", patched)

    # 落地原始数据
    with open(os.path.join(RAW, "index_kline_sina.jsonl"), "w", encoding="utf-8") as f:
        for b in sina:
            f.write(__import__("json").dumps(b, ensure_ascii=False) + "\n")
    with open(os.path.join(RAW, "index_kline_tencent.jsonl"), "w", encoding="utf-8") as f:
        for b in tencent:
            f.write(__import__("json").dumps(b, ensure_ascii=False) + "\n")

    # 中间 CSV (供 step5 建 parquet 使用)
    csv_path = os.path.join(RAW, "399101_kline.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trade_date", "open", "high", "low", "close", "volume"])
        for b in sina:
            w.writerow([b["trade_date"], b["open"], b["high"], b["low"], b["close"], b["volume"]])

    # ---- 双源交叉校验 ----
    s_map = {b["trade_date"]: b for b in sina}
    t_map = {b["trade_date"]: b for b in tencent}
    common = sorted(set(s_map) & set(t_map))
    close_diff = []
    vol_ratio = []
    for d in common:
        s, t = s_map[d], t_map[d]
        if s["close"]:
            close_diff.append(abs(s["close"] - t["close"]) / s["close"])
        if t["volume_hand"]:
            vol_ratio.append(s["volume"] / (t["volume_hand"] * 100.0))
    close_diff.sort()
    vol_ratio.sort()
    qc = {
        "sina_bars": len(sina), "sina_range": [sina[0]["trade_date"], sina[-1]["trade_date"]],
        "tencent_bars": len(tencent), "tencent_range": [tencent[0]["trade_date"], tencent[-1]["trade_date"]],
        "common_dates": len(common),
        "n_dates_only_in_sina": len(set(s_map) - set(t_map)),
        "n_dates_only_in_tencent": len(set(t_map) - set(s_map)),
        "dates_only_in_sina_sample": sorted(set(s_map) - set(t_map))[:10],
        "close_rel_diff_p50": close_diff[len(close_diff) // 2],
        "close_rel_diff_p99": close_diff[int(len(close_diff) * 0.99)],
        "close_rel_diff_max": close_diff[-1],
        "volume_ratio_p50": vol_ratio[len(vol_ratio) // 2],
        "volume_ratio_max": vol_ratio[-1],
        "volume_patched_days": patched,
        "note": "volume(sina)=股; tencent volume_hand=手, 比值应≈1 (即 sina_volume = tencent_volume_hand*100); "
                "新浪若干交易日成交量为0, 已用腾讯数据补全; 2011-12-13/14/15 两源收盘价存在 0.1%~0.5% 差异, 以新浪为准",
    }
    save_json(os.path.join(RAW, "index_kline_qc.json"), qc)
    log("index cross-check: %s", qc)


if __name__ == "__main__":
    main()