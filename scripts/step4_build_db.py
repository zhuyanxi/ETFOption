# -*- coding: utf-8 -*-
"""Step 4: assemble everything into one SQLite database.

Tables
------
etf_daily        510050 daily bars, raw + both adjustment conventions
etf_dividend     510050 cash-dividend / share-conversion events
option_contract  every historical 510050 option contract (listing & expiry dates)
option_daily     daily K-line of every option contract
meta             build provenance
data_dictionary  Chinese description of every column
"""
import csv
import gzip
import json
import os
import sqlite3
from collections import defaultdict

from common import RAW, ROOT, log

DB_PATH = os.path.join(ROOT, "510050_options.sqlite")
BUILD_TIME = "2026-11-27T21:15:00+08:00"

DDL = """
DROP TABLE IF EXISTS etf_daily;
CREATE TABLE etf_daily (
    trade_date   TEXT PRIMARY KEY,   -- 交易日 YYYY-MM-DD
    open         REAL,               -- 不复权 开盘
    high         REAL,
    low          REAL,
    close        REAL,
    pre_close    REAL,               -- 前收盘(不复权)
    volume       INTEGER,            -- 成交量(手)
    amount       REAL,               -- 成交额(元)
    pct_chg      REAL,               -- 涨跌幅(%)
    change       REAL,               -- 涨跌额(元)
    amplitude    REAL,               -- 振幅(%)
    turnover     REAL,               -- 换手率(%)
    adj_factor   REAL,               -- 乘法复权因子(后复权, 上市首日=1)
    cum_dividend REAL,               -- 截至当日累计已除息现金分红(元/份)
    open_qfq     REAL,               -- 乘法前复权(最新日=不复权价)
    high_qfq     REAL,
    low_qfq      REAL,
    close_qfq    REAL,
    open_hfq     REAL,               -- 乘法后复权(上市首日=不复权价)
    high_hfq     REAL,
    low_hfq      REAL,
    close_hfq    REAL,
    open_adj     REAL,               -- 减法前复权(东财/通达信口径)
    high_adj     REAL,
    low_adj      REAL,
    close_adj    REAL
);

DROP TABLE IF EXISTS etf_dividend;
CREATE TABLE etf_dividend (
    event_date    TEXT NOT NULL,     -- 除息日 / 拆分折算日
    event_type    TEXT NOT NULL,     -- dividend | split
    year          INTEGER,
    record_date   TEXT,              -- 权益登记日
    pay_date      TEXT,              -- 分红发放日
    cash_per_10   REAL,              -- 每10份派现(元)
    cash_per_share REAL,             -- 每份派现(元)
    split_type    TEXT,              -- 份额折算类型
    split_ratio   TEXT,              -- 拆分折算比例
    status        TEXT,              -- effective(已实施) / announced(已公告未实施)
    source        TEXT,
    PRIMARY KEY (event_date, event_type)
);

DROP TABLE IF EXISTS option_contract;
CREATE TABLE option_contract (
    security_id        TEXT PRIMARY KEY, -- 合约编码, 如 10000001
    contract_id        TEXT,             -- 合约交易代码(末态), 如 510050P2606A03600
    contract_id_initial TEXT,            -- 合约交易代码(挂牌时), 如 510050P2606M03600
    symbol             TEXT,             -- 合约简称(末态), 如 50ETF沽6月3507A
    symbol_initial     TEXT,             -- 合约简称(挂牌时), 如 50ETF沽6月3600
    side               TEXT,             -- C=认购 P=认沽
    side_cn            TEXT,             -- 认购/认沽
    strike             REAL,             -- 初始行权价(元/份)
    strike_after_adjust REAL,            -- 分红调整后行权价(未调整合约与初始相同)
    expiry_month       TEXT,             -- 到期月份 YYYY-MM
    is_adjusted        INTEGER,          -- 1=因分红调整过的合约(A/B后缀)
    adjust_date        TEXT,             -- 合约调整生效日(除息日), 未调整为 NULL
    list_date          TEXT,             -- 上市日
    expiry_date        TEXT,             -- 到期日(=最后交易日, 到期月第四个星期三)
    last_risk_date     TEXT,             -- 最后一次出现在官方风险指标表中的交易日
    n_risk_days        INTEGER,          -- 出现在官方风险指标表中的交易日数
    first_bar_date     TEXT,             -- 首根日K线日期
    last_bar_date      TEXT,             -- 末根日K线日期
    n_bars             INTEGER,          -- 日K线根数
    has_price_data     INTEGER           -- 1=有行情 0=无任何K线
);
CREATE INDEX idx_oc_month ON option_contract(expiry_month);
CREATE INDEX idx_oc_side  ON option_contract(side);
CREATE INDEX idx_oc_list  ON option_contract(list_date);

DROP TABLE IF EXISTS option_daily;
CREATE TABLE option_daily (
    security_id  TEXT NOT NULL,      -- 合约编码
    trade_date   TEXT NOT NULL,      -- 交易日
    open         REAL,
    high         REAL,
    low          REAL,
    close        REAL,
    volume       REAL,               -- 新浪口径成交量(原始值)
    qc_flag      TEXT,               -- ''=正常; 其余见 data_dictionary
    PRIMARY KEY (security_id, trade_date)
);
CREATE INDEX idx_od_date ON option_daily(trade_date);

DROP TABLE IF EXISTS meta;
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);

DROP TABLE IF EXISTS data_dictionary;
CREATE TABLE data_dictionary (
    table_name   TEXT,
    column_name  TEXT,
    description  TEXT,
    PRIMARY KEY (table_name, column_name)
);
"""

DICT = [
    ("etf_daily", "trade_date", "交易日 (YYYY-MM-DD)"),
    ("etf_daily", "open", "不复权开盘价(元)"),
    ("etf_daily", "high", "不复权最高价(元)"),
    ("etf_daily", "low", "不复权最低价(元)"),
    ("etf_daily", "close", "不复权收盘价(元)"),
    ("etf_daily", "pre_close", "前一交易日不复权收盘价(元)"),
    ("etf_daily", "volume", "成交量, 单位: 手 (1手=100份)"),
    ("etf_daily", "amount", "成交额, 单位: 元"),
    ("etf_daily", "pct_chg", "涨跌幅(%), 交易所口径(除息日以前收盘价调整后计算)"),
    ("etf_daily", "change", "涨跌额(元)"),
    ("etf_daily", "amplitude", "振幅(%)"),
    ("etf_daily", "turnover", "换手率(%)"),
    ("etf_daily", "adj_factor", "乘法复权因子: 后复权价 = 不复权价 × adj_factor; 上市首日=1.0; 每个除息日按 P_prev/(P_prev-每份分红) 累乘"),
    ("etf_daily", "cum_dividend", "截至该交易日已实施的累计每份现金分红(元/份)"),
    ("etf_daily", "open_qfq", "乘法前复权开盘价: 以最新交易日不复权价为基准回溯缩放, 推荐用于计算收益率/回测"),
    ("etf_daily", "high_qfq", "乘法前复权最高价"),
    ("etf_daily", "low_qfq", "乘法前复权最低价"),
    ("etf_daily", "close_qfq", "乘法前复权收盘价 (推荐)"),
    ("etf_daily", "open_hfq", "乘法后复权开盘价: 以上市首日不复权价为基准"),
    ("etf_daily", "high_hfq", "乘法后复权最高价"),
    ("etf_daily", "low_hfq", "乘法后复权最低价"),
    ("etf_daily", "close_hfq", "乘法后复权收盘价"),
    ("etf_daily", "open_adj", "减法前复权开盘价 = 不复权价 - 该日之后累计每份分红 (东方财富/通达信口径)"),
    ("etf_daily", "high_adj", "减法前复权最高价"),
    ("etf_daily", "low_adj", "减法前复权最低价"),
    ("etf_daily", "close_adj", "减法前复权收盘价; 与东方财富 fqt=1 序列逐日完全一致(最大差<0.000001)"),
    ("etf_dividend", "event_date", "除息日(现金分红)或拆分折算日"),
    ("etf_dividend", "event_type", "dividend=现金分红, split=份额折算/拆分"),
    ("etf_dividend", "year", "公告年度"),
    ("etf_dividend", "record_date", "权益登记日"),
    ("etf_dividend", "pay_date", "现金红利发放日"),
    ("etf_dividend", "cash_per_10", "每10份派发现金(元)"),
    ("etf_dividend", "cash_per_share", "每份派发现金(元) = cash_per_10/10, 即除息日理论价格下调幅度"),
    ("etf_dividend", "split_type", "拆分/折算类型"),
    ("etf_dividend", "split_ratio", "拆分折算比例, 如 1:1.1838"),
    ("etf_dividend", "status", "effective=已实施, announced=已公告但除息日尚未到来"),
    ("etf_dividend", "source", "数据来源"),
    ("option_contract", "security_id", "合约编码(交易所数字代码), 如 10000001; 分红调整时保持不变"),
    ("option_contract", "contract_id", "合约交易代码(末态), 如 510050P2606A03600; C=认购 P=认沽, 2606=到期年月, A=已调整, 03600=行权价×1000"),
    ("option_contract", "contract_id_initial", "挂牌时的合约交易代码, 如 510050P2606M03600 (未调整合约两者相同)"),
    ("option_contract", "symbol", "合约简称(末态), 如 50ETF沽6月3507A"),
    ("option_contract", "symbol_initial", "挂牌时的合约简称, 如 50ETF沽6月3600"),
    ("option_contract", "side", "C=认购(call), P=认沽(put)"),
    ("option_contract", "side_cn", "认购/认沽"),
    ("option_contract", "strike", "初始行权价(元/份), 取自挂牌时合约简称"),
    ("option_contract", "strike_after_adjust", "分红调整后的行权价(元/份); 未调整合约与 strike 相同"),
    ("option_contract", "expiry_month", "到期月份 (YYYY-MM)"),
    ("option_contract", "is_adjusted", "1=存续期内因标的分红调整过(简称带A/B), 0=未调整"),
    ("option_contract", "adjust_date", "合约调整生效日(=标的分红除息日); 未调整合约为 NULL"),
    ("option_contract", "list_date", "上市日: 该合约首个出现在上交所官方风险指标表中的交易日"),
    ("option_contract", "expiry_date", "到期日(=最后交易日): 到期月第四个星期三, 遇非交易日顺延"),
    ("option_contract", "last_risk_date", "该合约最后一次出现在官方风险指标表中的交易日; 交易所不在到期日当天发布该表, 故通常为到期日前一交易日"),
    ("option_contract", "n_risk_days", "该合约出现在官方风险指标表中的交易日数"),
    ("option_contract", "first_bar_date", "首根日K线日期(有成交的首个交易日)"),
    ("option_contract", "last_bar_date", "末根日K线日期"),
    ("option_contract", "n_bars", "日K线根数"),
    ("option_contract", "has_price_data", "1=有日K线数据, 0=无任何成交(无K线)"),
    ("option_daily", "security_id", "合约编码, 关联 option_contract.security_id"),
    ("option_daily", "trade_date", "交易日 (YYYY-MM-DD)"),
    ("option_daily", "open", "开盘价(元/份)"),
    ("option_daily", "high", "最高价(元/份)"),
    ("option_daily", "low", "最低价(元/份)"),
    ("option_daily", "close", "收盘价(元/份); 2015-02-09~11 源数据收盘价为0, 已置为 NULL"),
    ("option_daily", "volume", "成交量: 新浪原始字段。与交易所口径不一致(早期量级≈张, 2019年后≈成交份数), 仅建议用于相对流动性比较"),
    ("option_daily", "qc_flag", "K线质量标记: ''=通过; close_missing=收盘价缺失; high_below_close=最高价低于开/收盘; low_above_close=最低价高于开/收盘; high_lt_low=最高价低于最低价"),
    ("meta", "key", "元数据键"),
    ("meta", "value", "元数据值"),
]


def main():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(DDL)

    # ---------- etf_daily ----------
    with open(os.path.join(RAW, "etf_510050_daily.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cols = ["trade_date", "open", "high", "low", "close", "pre_close", "volume", "amount",
            "pct_chg", "change", "amplitude", "turnover",
            "adj_factor", "cum_dividend",
            "open_qfq", "high_qfq", "low_qfq", "close_qfq",
            "open_hfq", "high_hfq", "low_hfq", "close_hfq",
            "open_adj", "high_adj", "low_adj", "close_adj"]
    data = []
    for r in rows:
        rec = []
        for c in cols:
            v = r.get(c)
            if c == "trade_date":
                rec.append(v)
            elif c == "volume":
                rec.append(int(float(v)) if v not in (None, "") else None)
            elif v in (None, ""):
                rec.append(None)
            else:
                rec.append(float(v))
        data.append(rec)
    cur.executemany(
        f"INSERT INTO etf_daily ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", data)
    cur.execute("CREATE INDEX idx_etf_daily_date ON etf_daily(trade_date)")
    log.info("etf_daily: %d rows", len(data))

    # ---------- etf_dividend ----------
    div = json.load(open(os.path.join(RAW, "etf_510050_dividend.json"), encoding="utf-8"))
    last_date = rows[-1]["trade_date"]
    ev = []
    for d in div["dividends"]:
        ev.append((d["ex_date"], "dividend", d["year"], d["record_date"], d["pay_date"],
                   d["cash_per_10"],
                   round(d["cash_per_10"] / 10.0, 6) if d["cash_per_10"] else None,
                   None, None,
                   "effective" if d["ex_date"] <= last_date else "announced",
                   "天天基金 f10 分红送配 (fundf10.eastmoney.com/fhsp_510050.html)"))
    for s in div["splits"]:
        ev.append((s["split_date"], "split", s["year"], None, None, None, None,
                   s["split_type"], s["split_ratio"],
                   "effective" if s["split_date"] <= last_date else "announced",
                   "天天基金 f10 分红送配 (fundf10.eastmoney.com/fhsp_510050.html)"))
    ev.sort(key=lambda x: (x[0], x[1]))
    cur.executemany("INSERT OR REPLACE INTO etf_dividend VALUES (?,?,?,?,?,?,?,?,?,?,?)", ev)
    log.info("etf_dividend: %d rows", len(ev))

    # ---------- option_contract ----------
    with open(os.path.join(RAW, "option_contracts.csv"), encoding="utf-8") as f:
        cons = list(csv.DictReader(f))
    bars_meta = defaultdict(lambda: [None, None, 0])
    with gzip.open(os.path.join(RAW, "option_bars.csv.gz"), "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m = bars_meta[r["security_id"]]
            d = r["trade_date"]
            if m[0] is None or d < m[0]:
                m[0] = d
            if m[1] is None or d > m[1]:
                m[1] = d
            m[2] += 1

    recs = []
    for c in cons:
        sid = c["security_id"]
        fb, lb, nb = bars_meta.get(sid, [None, None, 0])
        recs.append((
            sid, c["contract_id"], c["contract_id_initial"], c["symbol"], c["symbol_initial"],
            c["side"], c["type_cn"],
            float(c["strike_initial"]) if c["strike_initial"] else None,
            float(c["strike_after_adjust"]) if c["strike_after_adjust"] else None,
            c["expiry_month"], int(c["is_adjusted"]), c["adjust_date"] or None,
            c["list_date"], c["expiry_date"], c["last_risk_date"], int(c["n_risk_days"]),
            fb, lb, nb, 1 if nb > 0 else 0,
        ))
    cc = ("security_id,contract_id,contract_id_initial,symbol,symbol_initial,side,side_cn,"
          "strike,strike_after_adjust,expiry_month,is_adjusted,adjust_date,"
          "list_date,expiry_date,last_risk_date,n_risk_days,first_bar_date,last_bar_date,"
          "n_bars,has_price_data")
    cur.executemany(
        f"INSERT OR REPLACE INTO option_contract ({cc}) VALUES ({','.join('?' * 20)})", recs)
    log.info("option_contract: %d rows", len(recs))

    # ---------- option_daily ----------
    n = 0
    with gzip.open(os.path.join(RAW, "option_bars.csv.gz"), "rt", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        batch = []
        for r in reader:
            close = float(r["close"]) if r["close"] not in ("", None) else None
            batch.append((r["security_id"], r["trade_date"], float(r["open"]), float(r["high"]),
                          float(r["low"]), close, float(r["volume"]), r["qc_flag"] or ""))
            n += 1
            if len(batch) >= 50000:
                cur.executemany("INSERT OR REPLACE INTO option_daily VALUES (?,?,?,?,?,?,?,?)", batch)
                batch = []
        if batch:
            cur.executemany("INSERT OR REPLACE INTO option_daily VALUES (?,?,?,?,?,?,?,?)", batch)
    log.info("option_daily: %d rows", n)

    cur.executemany("INSERT OR REPLACE INTO data_dictionary VALUES (?,?,?)", DICT)

    # ---------- meta ----------
    meta = {
        "db_name": "510050_options.sqlite",
        "subject": "华夏上证50ETF (510050) 及其全部历史期权合约",
        "build_time": BUILD_TIME,
        "etf_price_source": "东方财富 push2his kline (secid=1.510050, klt=101); 用新浪 fund_etf_hist_sina 独立比对通过",
        "etf_dividend_source": "天天基金 f10 分红送配 (fundf10.eastmoney.com/fhsp_510050.html)",
        "option_contract_source": "上海证券交易所 query.sse.com.cn 期权风险指标接口, 按交易日逐日扫描 2015-02-09 起",
        "option_price_source": "新浪财经 StockOptionDaylineService.getSymbolInfo (含已到期/已调整合约)",
        "etf_date_range": f"{rows[0]['trade_date']} .. {rows[-1]['trade_date']}",
        "option_date_range": f"{min(c['list_date'] for c in cons)} .. {max(c['expiry_date'] for c in cons)}",
        "etf_rows": str(len(data)),
        "option_contract_rows": str(len(recs)),
        "option_daily_rows": str(n),
        "dividend_rows": str(sum(1 for x in ev if x[1] == "dividend")),
        "split_rows": str(sum(1 for x in ev if x[1] == "split")),
        "adjustment_convention": ("乘法复权(qfq/hfq 列)为主, 另提供减法前复权(adj 列, 东财/通达信口径)。"
                                  "复权因子由分红表中的除息日与每份分红精确重算, 并与东财 hfq 逐日校验。"
                                  "2005-02-04 的 1:1.1838 份额折算发生在 ETF 上市(2005-02-23)之前, 价内无需调整。"
                                  "2026-12-02 除息尚未实施, 未计入复权。"),
        "option_price_note": ("期权价格为不复权原始成交价。若存续期内标的分红, 同一 security_id 的合约代码会由 M 变为 A、"
                              "行权价与合约单位同步调整(见 adjust_date / strike / strike_after_adjust)。"),
        "option_volume_note": "新浪期权成交量字段口径不统一(早期≈张, 2019年后≈成交份数), 仅作相对流动性参考",
        "option_no_trade_note": "option_daily 仅包含有成交的交易日, 无成交日不生成K线",
        "option_data_cleaning": ("剔除新浪生成的节假日K线 320 行(2016-10-03~07 等) 与已摘牌合约的僵尸报价 1591 行(日期落在挂牌区间之外); "
                                 "2015-02-09~11 收盘价为0 的 136 行保留 OHLC 但 close 为 NULL; "
                                 "另有 1440 行 OHLC 自洽性异常(收盘价略高于最高价/低于最低价)保留原值并以 qc_flag 标记。"),
        "calendar": "交易日历取自 510050 ETF 日K线",
    }
    cur.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)", list(meta.items()))
    con.commit()

    # ---------- stats ----------
    for tbl in ("etf_daily", "etf_dividend", "option_contract", "option_daily"):
        cur.execute(f"SELECT COUNT(*) FROM {tbl}")
        print(f"{tbl:16s} {cur.fetchone()[0]:>9d} rows")
    cur.execute("PRAGMA page_count")
    pages = cur.fetchone()[0]
    cur.execute("PRAGMA page_size")
    psize = cur.fetchone()[0]
    print(f"db size ~ {pages * psize / 1024 / 1024:.1f} MB -> {DB_PATH}")
    con.close()


if __name__ == "__main__":
    main()
