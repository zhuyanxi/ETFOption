# -*- coding: utf-8 -*-
"""Shared helpers for the 399101 (中小综指) data download pipeline.

数据源
------
* 深交所官网指数样本股接口 : 399101 当前成分股 (中小企业综合指数)
* 新浪财经 KLC 历史行情接口 : 指数 / 个股全部历史日K (不复权 OHLCV + 成交额)
* 新浪财经 hfq/qfq 因子接口 : 个股后复权 / 前复权因子
* 东方财富 datacenter      : 个股历史财务报表 (资产负债表/利润表/现金流量表 + 主要指标)

运行环境: /Users/pingli/.pyenv/versions/3.13.2/bin/python3
(依赖 akshare 提供的 hk_js_decode JS 解码器与 mini-racer, pandas, pyarrow)
"""
import gzip
import io
import json
import os
import random
import socket
import threading
import time
import urllib.parse
import urllib.request

# ---------------------------------------------------------------- IPv4 only
# 本机 IPv6 出口不通, 而东财/新浪的 CDN 会优先返回 IPv6, 强制解析 IPv4 避免超时
_orig_getaddrinfo = socket.getaddrinfo


def _getaddrinfo_ipv4(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)


socket.getaddrinfo = _getaddrinfo_ipv4

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "399101")
RAW = os.path.join(OUT, "_raw")
LOGS = os.path.join(ROOT, "logs")
for _d in (OUT, RAW, LOGS):
    os.makedirs(_d, exist_ok=True)

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

HEADERS = {
    "User-Agent": UA,
    "Accept": "*/*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}
SINA_HEADERS = {**HEADERS, "Referer": "https://finance.sina.com.cn/"}
SZSE_HEADERS = {**HEADERS, "Referer": "https://www.szse.cn/market/index/szse/index.html"}
EM_HEADERS = {**HEADERS, "Referer": "https://data.eastmoney.com/"}
TX_HEADERS = {**HEADERS, "Referer": "https://gu.qq.com/"}

# ---------------------------------------------------------------- URLs
SINA_INDEX_KLC = "https://finance.sina.com.cn/realstock/company/{sym}/hisdata/klc_kl.js"
SINA_STOCK_KLC = "https://finance.sina.com.cn/realstock/company/{sym}/hisdata_klc2/klc_kl.js"
SINA_HFQ = "https://finance.sina.com.cn/realstock/company/{sym}/hfq.js"
SINA_QFQ = "https://finance.sina.com.cn/realstock/company/{sym}/qfq.js"
SZSE_CONS = "https://www.szse.cn/api/report/ShowReport/data"
TX_KLINE = "https://web.ifzq.gtimg.cn/appstock/app/kline/kline"
EM_DATACENTER = "https://datacenter-web.eastmoney.com/api/data/v1/get"

_lock = threading.Lock()


def log(msg, *args):
    if args:
        msg = msg % args
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    with _lock:
        print(line, flush=True)
        with open(os.path.join(LOGS, "399101.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def http_get(url, headers=None, timeout=30, tries=5, params=None):
    """GET bytes, retry with jitter, gzip handled."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**HEADERS, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.GzipFile(fileobj=io.BytesIO(data)).read()
                return data
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.4 * (i + 1) + random.random() * 0.5)
    raise last  # type: ignore[misc]


def http_get_text(url, headers=None, timeout=30, tries=5, params=None):
    return http_get(url, headers=headers, timeout=timeout, tries=tries, params=params).decode(
        "utf-8", errors="ignore")


def http_get_json(url, headers=None, timeout=30, tries=5, params=None):
    return json.loads(http_get_text(url, headers=headers, timeout=timeout, tries=tries,
                                    params=params))


# ---------------------------------------------------------------- Sina KLC decode
# 新浪 KLC 接口返回的是一段自研压缩的 JS 字符串, akshare 内置了可执行的 JS 解码函数.
# 注意: V8 (mini-racer) 不支持多实例并发初始化 (会触发 address_pool_manager FATAL),
# 因此全进程只创建一个 MiniRacer 实例, 解码调用用全局锁串行化 (单次解码仅 ~10ms).
_js_lock = threading.Lock()
_js = None


def _decoder():
    global _js
    if _js is None:
        from akshare.stock.cons import hk_js_decode
        import py_mini_racer
        js = py_mini_racer.MiniRacer()
        js.eval(hk_js_decode)
        _js = js
    return _js


def decode_sina_klc(text):
    """\'var KLC_KL_sz000001="....";\' -> list[dict]"""
    payload = text.split("=", 1)[1].split(";", 1)[0].replace('"', "")
    with _js_lock:
        return _decoder().call("d", payload)


def decode_sina_factor(text):
    """\'var sz000001hfq={"total":..,"data":[...]}\n/* 反爬注释 */\' -> dict

    新浪该接口第 1 行是赋值语句, 第 2 行是 /* ... */ 干扰注释, 只取第一行.
    """
    payload = text.split("=", 1)[1].strip().split("\n", 1)[0].strip()
    if payload.endswith(";"):
        payload = payload[:-1]
    return json.loads(payload)


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


class JsonlGzWriter:
    """Append-only gzip JSONL writer (thread safe), used for raw download landing."""

    def __init__(self, path, flush_every=20):
        self.path = path
        self.f = gzip.open(path, "at", encoding="utf-8")
        self.lock = threading.Lock()
        self.n = 0
        self.flush_every = flush_every

    def write(self, obj):
        line = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        with self.lock:
            self.f.write(line + "\n")
            self.n += 1
            if self.n % self.flush_every == 0:
                self.f.flush()

    def close(self):
        with self.lock:
            self.f.flush()
            self.f.close()


def read_jsonl_gz(path):
    if not os.path.exists(path):
        return
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def done_codes(path, key="code"):
    """Resume support: codes already present in the raw jsonl.gz"""
    out = set()
    if os.path.exists(path):
        for obj in read_jsonl_gz(path):
            try:
                out.add(str(obj[key]))
            except Exception:  # noqa: BLE001
                pass
    return out