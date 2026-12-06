# 399101 中小企业综合指数（中小综指）数据集

**指数**: 399101 中小企业综合指数（深证系列，俗称"中小综指"）
**成分股**: 956 只（深交所官网 2026-12-01 时点样本）
**数据截止**: 2026-12-01（下载日 2026-12-01）
**内容**: 指数全部历史日K + 全部成分股历史日K（不复权/前复权/后复权）+ 全部成分股历史季报与年报（结构化财务报表）

---

## 1. 文件清单

| 文件 | 行数 | 大小 | 说明 |
|---|---:|---:|---|
| `399101_kline.parquet` | 5,222 | 293 KB | 指数日K，2005-06-08 ~ 2026-12-01 |
| `stocks_float_shares.parquet` | 38,759 | 296 KB | 历史流通股本（股），用于计算历史流通市值/小市值因子 |
| `399101_constituents.csv` | 956 | 95 KB | 成分股清单（代码/名称/总股本/流通股本/行业/纳入计算标志） |
| `399101_trade_calendar.csv` | 5,222 | 61 KB | 交易日历（由指数日K推导） |
| `stocks_kline_by_year/` | 23 个文件 | 261 MB | 个股日K按自然年拆分：`399101_stocks_kline_{年份}.parquet`（2004~2026），另含 `manifest.csv`；全历史=各年文件合并 |
| `financials/399101_balance_sheet.parquet` | 62,633 | 44.4 MB | 资产负债表全量科目 × 103 个报告期 |
| `financials/399101_income_statement.parquet` | 64,821 | 31.6 MB | 利润表全量科目 × 103 个报告期 |
| `financials/399101_cashflow_statement.parquet` | 64,353 | 39.7 MB | 现金流量表全量科目 × 100 个报告期 |
| `financials/399101_key_indicators.parquet` | 64,841 | 5.7 MB | 主要财务指标（EPS/ROE/毛利率/营收净利同比等） |
| `QC_REPORT.md` | — | 3.7 KB | 数据质量报告（自动生成） |
| `_raw/` | — | 228 MB | 原始下载落地数据（gzip JSONL，可复现/增量续传，可删除） |

> 说明：需求中的 `399101_kline.parpuet` 为 `399101_kline.parquet` 的笔误，已按 parquet 格式保存。

---

## 2. 字段字典

### 2.1 指数日K `399101_kline.parquet`

| 字段 | 类型 | 说明 |
|---|---|---|
| trade_date | date | 交易日 |
| open / high / low / close | double | 指数点位（不复权，指数无复权概念） |
| volume | int64 | 成交量，单位：**股** |
| pct_chg | double | 日涨跌幅（%），基于 close 计算 |
| amplitude | double | 日振幅（%）= (high-low)/前收盘 |

### 2.2 成分股日K `399101_stocks_kline.parquet`

| 字段 | 类型 | 说明 |
|---|---|---|
| stock_code / stock_name | string | 股票代码（6位）/ 名称 |
| trade_date | date | 交易日 |
| open / high / low / close | double | **不复权**开高低收（元） |
| volume | int64 | 成交量，单位：**股**（= 手 × 100） |
| amount | double | 成交额，单位：**元** |
| hfq_factor | double | 后复权因子（累计乘数，单调不减，首个交易日≈1） |
| qfq_factor | double | 前复权因子（累计除数，最新交易日=1） |
| open_hfq/high_hfq/low_hfq/close_hfq | double | 后复权价 = 不复权价 × hfq_factor |
| open_qfq/high_qfq/low_qfq/close_qfq | double | 前复权价 = 不复权价 ÷ qfq_factor |
| pct_chg | double | 日涨跌幅（%），基于**前复权**收盘价计算（除权日不跳空） |

复权口径说明（新浪财经因子）：

- `hfq = raw × hfq_factor`，以上市首日为基准，历史数据不会随新数据变化，适合做长期收益/回测；
- `qfq = raw ÷ qfq_factor`，以**最新交易日**为基准，新增数据后历史前复权价会整体缩放，适合看图；
- 若做收益率计算，优先用 `close_hfq` 或 `close_qfq`，不要直接用不复权 close（除权日会出现假跳空）；
- 停牌日不产生记录（数据为"有成交的交易日"集合）。

### 2.2.1 按年拆分文件 `stocks_kline_by_year/`

`399101_stocks_kline.parquet` 已按自然年拆分为 23 个独立文件，**字段、dtype、行内容与总表完全一致**：

```
stocks_kline_by_year/
├── 399101_stocks_kline_2004.parquet
├── 399101_stocks_kline_2005.parquet
├── ...
├── 399101_stocks_kline_2026.parquet   # 2026 年截至 2026-12-01
└── manifest.csv                        # 每年行数/股票数/日期区间/文件大小
```

| 年份 | 行数 | 涉及股票数 | 当年文件大小 |
|---|---:|---:|---:|
| 2004 | 3,864 | 35 | 0.3 MB |
| 2005 | 9,018 | 47 | 0.7 MB |
| 2006 | 13,699 | 95 | 1.1 MB |
| 2007 | 32,342 | 191 | 2.7 MB |
| 2008 | 56,240 | 259 | 4.8 MB |
| 2009 | 64,421 | 309 | 5.6 MB |
| 2010 | 96,272 | 495 | 8.2 MB |
| 2011 | 132,106 | 605 | 11 MB |
| 2012 | 151,869 | 656 | 12 MB |
| 2013 | 151,435 | 656 | 12 MB |
| 2014 | 152,549 | 684 | 13 MB |
| 2015 | 142,467 | 721 | 13 MB |
| 2016 | 163,899 | 767 | 14 MB |
| 2017 | 184,012 | 846 | 15 MB |
| 2018 | 197,924 | 866 | 15 MB |
| 2019 | 213,723 | 892 | 16 MB |
| 2020 | 221,406 | 946 | 17 MB |
| 2021 | 231,775 | 956 | 17 MB |
| 2022 | 231,066 | 956 | 17 MB |
| 2023 | 231,116 | 956 | 17 MB |
| 2024 | 231,106 | 956 | 17 MB |
| 2025 | 231,934 | 956 | 17 MB |
| 2026 | 210,032 | 956 | 14 MB |
| **合计** | **3,354,275** | — | **261 MB** |

> "涉及股票数" = 该年有行情的成分股只数（早年成分股陆续上市，2004 年仅 35 只）。
> 逐年文件行数之和 = 总表行数 3,354,275，已逐文件校验 schema、股票集合、收盘价合计一致。

### 2.3 财务报表 `financials/*.parquet`

每行 = 一只股票的一个报告期，字段 = 东财 F10 对应报表的全部会计科目。

| 公共字段 | 类型 | 说明 |
|---|---|---|
| stock_code / stock_name | string | 股票代码 / 名称 |
| template | string | 报表模板：`通用` / `银行` / `证券` |
| REPORT_DATE | date | 报告期（1999-12-31 ~ 2026-09-30） |
| REPORT_TYPE | string | 报告类型：`年报` / `中报` / `一季报` / `三季报` |
| REPORT_DATE_NAME | string | 报告期名称，如 `2025年报` |
| NOTICE_DATE / UPDATE_DATE | date | 公告日 / 更新日 |

- 行数覆盖：956 / 956 只成分股全部有数据；报告期 `REPORT_DATE` 唯一（每股每期一行）。
- 利润表口径：年报 17,824 行、三季报 15,905 行、中报 15,743 行、一季报 15,349 行（其余各表数量略有差异）。
- 各表科目数（列数）：资产负债表 357、利润表 233、现金流量表 385、主要指标 39。
- **银行/证券/期货股**（16 只，如宁波银行、国信证券、瑞达期货）的资产负债表与现金流量表使用行业专属模板，
  其科目与通用模板不同；构建时对三种模板做了**列并集**，非本行业字段为 null（用 `template` 字段区分）。
- 报告期早于上市日的行（招股书披露的历史财务数据）予以保留。
- 注意：报表为**按报告期组织的累计口径**结构化数据（非公告 PDF 原文）；一季报/中报/三季报为年内累计数，年报为全年累计数。

---

## 3. 数据来源与抓取方法

| 数据 | 来源 | 接口 |
|---|---|---|
| 成分股清单 | 深圳证券交易所 | `www.szse.cn/api/report/ShowReport/data` (CATALOGID=1747, ZSDM=399101)，2026-12-01 时点 |
| 指数历史日K | 新浪财经 KLC 全量历史行情 | `finance.sina.com.cn/realstock/company/sz399101/hisdata/klc_kl.js`（自研压缩格式，用 akshare 的 `hk_js_decode` + mini-racer 解码） |
| 指数交叉校验 | 腾讯证券 | `web.ifzq.gtimg.cn/appstock/app/kline/kline`（逐年分页） |
| 个股历史日K | 新浪财经 KLC 全量历史行情 | `.../sz{code}/hisdata_klc2/klc_kl.js` |
| 个股复权因子 | 新浪财经 | `.../sz{code}/hfq.js`、`.../sz{code}/qfq.js` |
| 财务报表 | 东方财富数据中心 F10 | `datacenter-web.eastmoney.com/api/data/v1/get`，`RPT_F10_FINANCE_GBALANCE / GINCOME / GCASHFLOW`（通用）、`B* / S*`（银行/证券）、`RPT_LICO_FN_CPD`（主要指标） |

抓取实现见 `../scripts/399101_*.py`（Python 3.13 + akshare + pandas + pyarrow）。全部请求带重试与断点续传。

---

## 4. 数据质量（详见 QC_REPORT.md）

- **指数**：5,222 个交易日无重复、无缺失；OHLC 逻辑异常 0 行；日涨跌幅范围 -9.24% ~ +9.80%。
  - 与腾讯行情交叉校验：5,101 个共同交易日收盘价中位相对偏差 2.7e-07、p99 2.2e-06；
  - 新浪缺失的 2 个零成交量交易日（2008-11-13、2008-11-27）已用腾讯成交量补全；
  - 2005-06-08 ~ 2005-11-30 为指数建仓初期，腾讯无此段数据，新浪完整覆盖。
- **个股**：3,354,275 行；956 只股票全部覆盖；无重复、OHLC 异常 0 行；每股中位 3,754 根K线。
  - 每股 hfq_factor 单调不减：956/956 通过；最新一根 bar 的 close_qfq = close（前复权基准正确）；
  - 与 akshare 独立实现（`stock_zh_a_daily`）抽样 5 只股票交叉验证：前/后复权收盘价最大差异 0.005 元（仅四舍五入误差）；
  - |日涨跌幅|>11% 仅 18 行，全部为股改/重组复牌、新股首日等无涨跌幅限制日（如协鑫集成 2015-08-12 复牌 +1975%），非数据错误；
  - 6 行成交量为 0（停牌占位记录），保持源数据原样。
- **财报**：4 张表均覆盖 956/956 只成分股；`(stock_code, REPORT_DATE)` 无重复；报告期 103 个（1999-12-31 ~ 2026-09-30）。

---

## 5. 已知局限与使用注意

1. **成分股为最新时点（2026-12-01）样本**，不包含历史被剔除或已退市的股票——做历史回测/横截面研究时存在幸存者偏差。
   免费的"历史成分股变更"数据较难获取，如需可另行补充。
2. **指数无成交额字段**：新浪/腾讯免费指数日K均只提供成交量。可用成分股 `amount` 按日加总近似（注意同样受限于当前成分股样本）。
3. **2011-12-13/14/15 三天**新浪与腾讯指数收盘价相差 0.1%~0.5%（成交量差异也较大），本数据集以新浪为准；2011-02-24 腾讯成交量疑为异常，未采用。
4. **财报是结构化科目数据而非公告 PDF**；如需原始季报/年报 PDF（巨潮资讯），需另行下载（约 7.6 万份文件）。
5. **前复权价会随新数据滚动**：qfq 以最新交易日为基准，后续追加新数据后历史 qfq 数值会整体缩放；做复权收益率请使用 `*_hfq` 或每日 `pct_chg`。
6. 个股行情为**有成交交易日**序列，停牌期间无记录；如需严格日历对齐请用 `399101_trade_calendar.csv` 做 reindex。

---

## 6. 快速使用

```python
import pandas as pd

# 指数日K
idx = pd.read_parquet("399101_kline.parquet")

# 个股日K（按年文件读取；每年一个 parquet，schema 一致）
y2020 = pd.read_parquet("stocks_kline_by_year/399101_stocks_kline_2020.parquet")
stk = y2020[y2020.stock_code.isin(["002001", "002415"])]
ret = stk.sort_values(["stock_code", "trade_date"]).groupby("stock_code")["close_hfq"].pct_change()

# 全历史合并（pyarrow dataset 直接读整个目录）
import pyarrow.dataset as ds
allstk = ds.dataset("stocks_kline_by_year", format="parquet").to_table(
    columns=["stock_code", "trade_date", "close_hfq"]).to_pandas()

# 某只股票的年报（利润表）
inc = pd.read_parquet("financials/399101_income_statement.parquet",
                      filters=[("stock_code", "=", "002001")])
annual = inc[inc.REPORT_TYPE == "年报"].sort_values("REPORT_DATE")

# 全市场某年营收（注意：季报为累计口径，需取年报/四季度）
rev_2025 = inc[(inc.REPORT_TYPE == "年报") & inc.REPORT_DATE.astype(str).str.startswith("2025")] \
    ["TOTAL_OPERATE_INCOME"]
```

---

## 7. 复现方式

```bash
cd ../scripts
python 399101_step1_constituents.py       # 深交所成分股
python 399101_step2_index.py              # 指数日K + 腾讯交叉校验
python 399101_step3_stocks.py             # 956 只个股日K + 复权因子
python 399101_step4_financials.py         # 全部成分股财报（通用模板）
python 399101_step4b_financial_sector.py  # 银行/证券行业专属报表模板
python 399101_step5_build.py              # 构建 parquet
python 399101_step6_qc.py                 # QC 报告
python 399101_step7_split_by_year.py      # 个股日K按年拆分
python 399101_step8_shares.py             # 历史流通股本（小市值因子用）
```

运行环境：`/Users/pingli/.pyenv/versions/3.13.2/bin/python3`（需 akshare、mini-racer、pandas、pyarrow）。
`_raw/` 为原始落地数据，删除后重新运行 step5 之前需重新抓取。

---

## 8. 增强策略研究（小市值 + 财务因子）

基于本数据集（956 只成分股日K + 历史财报 + 历史流通股本）做了一份中小综指增强策略研究：

- **研究报告**：[../output/399101_enhance_report.html](../output/399101_enhance_report.html)（单文件离线 HTML）
- **研究脚本**：`../scripts/enh399101_lib.py`（数据/因子）、`enh399101_research.py`（IC/分层）、
  `enh399101_backtest.py`（回测）、`enh399101_report_data.py`、`render_enh399101.py`
- **数据抓取补充**：`../scripts/399101_step8_shares.py`（历史流通股本）
- **中间结果**：`../output/enh399101_research.json`、`enh399101_backtest.json`、
  `enh399101_payload.json`、`enh399101_nav.csv`、`enh399101_yearly.csv`

核心结论（2009-01 ~ 2026-12，月度调仓，单边成本 0.15%，PIT 财报）：

| 组合 | 年化 | 年化超额(vs 399101) | 最大回撤 | IR |
|---|---:|---:|---:|---:|
| 399101 指数 | 8.1% | – | -60.7% | – |
| 等权全部成分股 | 12.8% | +4.7% | -62.0% | 0.41 |
| 纯小市值 Top50 | 26.2% | +18.0% | -53.2% | 1.03 |
| 小市值+价值+质量+成长 Top50（主策略） | 20.9% | +12.7% | -52.1% | 0.84 |
| 小市值50%+财务因子50% Top50（均衡建议） | 22.9% | +14.8% | -54.2% | 0.91 |

> ⚠️ 重要局限：股票池为 2026-12-01 现存成分股，未包含历史剔除/退市股票，**存在明显幸存者偏差**，小市值因子的真实超额会低于回测；
> 回测未考虑历史 ST 标记、跌停卖出限制等实盘约束。结论用于因子方向性验证，不代表可实现收益。