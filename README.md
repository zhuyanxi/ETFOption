# 510050 上证50ETF 期权数据库与策略研究

一个 SQLite 文件装下 **510050 及其全部历史期权合约的日线数据**（约 45 MB），并在这份数据上做了一整套策略回测：从基础的认沽牛市价差，到估值择时、仓位管理、波动率与衍生结构研究。

- **数据**：ETF 2005-02-23 ~ 2026-11-27；期权 2015-02-09（上市首日）~ 2026-11-27，5,098 个合约、363,066 根日K线。
- **产出**：27 份单文件 HTML 回测报告（离线可看）、逐轮 CSV、SQLite 数据库。

## 目录

- [1. 项目简介](#1-项目简介)
- [2. 数据资产](#2-数据资产)
- [3. 策略总览](#3-策略总览)
- [4. 核心策略详解](#4-核心策略详解)
- [5. 衍生与增强研究](#5-衍生与增强研究)
- [6. 已验证无效的改动](#6-已验证无效的改动)
- [7. 常用查询](#7-常用查询)
- [8. 目录结构与复现](#8-目录结构与复现)
- [9. 免责声明](#9-免责声明)

---

## 1. 项目简介

**数据层**

- 从零重建 510050 的 ETF 日线与全部期权合约元数据（上市日、到期日、行权价、分红调整），每个字段都能在 data_dictionary 里查到口径；
- 期权行情覆盖**已摘牌、已分红调整**的合约——这是大部分免费源缺失的部分；
- 复权因子由分红事件精确重算，与东方财富逐日完全一致。

**策略层**

- 一个通用回测引擎（scripts/backtest.py）：支持滚动持有、持有到期、到期前平仓、权利金过滤、趋势过滤、外部闸门（估值/波动率）等；
- 在此之上做了 20+ 组回测：基础价差、资金约束、仓位扫描、估值择时、IV 过滤、马丁格尔、铁蝶式、备兑、国债逆回购、混合策略等；
- 每个结论都有可复现的 HTML 报告 + CSV 明细。

**快速开始**

~~~python
import sqlite3
con = sqlite3.connect("510050_options.sqlite")
for r in con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date DESC LIMIT 5"):
    print(r)
~~~

---

## 2. 数据资产

| 表 | 行数 | 内容 |
|---|---|---|
| etf_daily | 5,290 | 510050 日K线：不复权 + 乘法复权（前/后）+ 减法前复权（东财口径）+ 复权因子 |
| etf_dividend | 20 | 现金分红 19 次 + 份额折算 1 次（2005-02-04，1:1.1838） |
| option_contract | 5,098 | 全部历史合约：上市日、到期日、行权价、认购/认沽、分红调整信息 |
| option_daily | 363,066 | 全部合约的日K线（OHLCV） |
| index_valuation | 263 | 上证50 PE(TTM)/PE/市净率，月频 2005-01 ~ 2026-11 |
| iv_qvix | 2,851 | 50ETF 期权 QVIX 波动率指数（第三方，2015-02 ~ 2026-11） |
| iv_atm | 2,864 | **自建** 30 日 ATM 隐含波动率（日频，2015-02 ~ 2026-11） |
| data_dictionary / meta | 67 / 20 | 字段说明、来源与清洗记录 |

**数据来源**

| 内容 | 来源 |
|---|---|
| ETF 日K线 | 东方财富 push2his（与新浪逐日比对通过） |
| ETF 分红/拆分 | 天天基金 f10「分红送配」 |
| 期权合约清单 | 上交所风险指标接口，逐日扫描 2,867 个交易日 |
| 期权日K线 | 新浪 StockOptionDaylineService（唯一保留已到期合约历史的免费源） |
| 上证50 估值 | 乐咕乐股（月频 PE/PB） |

**复权口径**（细节见 scripts/step4_build_db.py）

- 乘法复权：adj_factor_t = adj_factor_{t-1} × P_{t-1} / (P_{t-1} − 每份分红_t)，每个除息日累乘；
- close_qfq 适合算收益率/回测，close_hfq 适合做稳定价格序列；
- *_adj 是东财/通达信的减法前复权，与之逐日比对完全一致。

**分红调整合约**：security_id 不变、行情连续；contract_id 从 M 变 A（二次调整变 B），行权价和合约单位同步调整，1,048 个调整合约的行权价已 100% 反推校验。

**质量核验**（raw/qc_report.txt）：ETF 5,290 行无重复、OHLC 逻辑 0 异常；合约到期日 100% 符合「第四个星期三」规则；期权日K线 363,066 行 0 重复、0 行越界；与上交所当日接口交叉验证 92/92 合约收盘价完全一致。

**已剔除的脏数据**：新浪节假日伪K线 320 行、已摘牌合约僵尸报价 1,591 行、上市头三天 close=0 共 136 行（保留 OHLC，close 置 NULL 并打标 qc_flag）。

---

## 3. 策略总览

> 单位说明：「单组累计」= 每 1 组价差（卖 1 张 + 买 1 张）在整个区间的累计盈亏（元）；资金类结果均为 30 万本金、2.5 元/张/边手续费的复利回测。

| # | 策略 | 一句话规则 | 关键结果 | 报告 |
|---|---|---|---|---|
| 1 | **V0 30 天滚动** | 到期日开 ATM/ATM−0.1 认沽价差，持有 30 个自然日 | 141 轮，单组 +3,619 元，胜率 58.9% | [backtest_report.html](output/backtest_report.html) |
| 2 | **持有到期** | 同上，但持有到到期日按内在价值结算 | 142 轮，单组 +9,047 元，胜率 70.4% | [backtest_report_expiry.html](output/backtest_report_expiry.html) |
| 3 | **V2 到期前 6 日平仓** | 同上，但到期前第 6 个交易日平仓，避开最后一周 gamma | 142 轮，单组 **+9,908 元**，盈亏比 0.90 | [strategy_upgrade.html](output/strategy_upgrade.html) |
| 4 | **V2+ 权利金过滤** | V2 + 权利金/宽度 ≥ 30% 才开仓 | 101 轮，单组 +9,163 元，**盈亏比 1.01** | [strategy_upgrade.html](output/strategy_upgrade.html) |
| 5 | **两策略对比** | V0 vs 持有到期的逐轮对照 | 到期结算优于固定 30 天 | [strategy_compare.html](output/strategy_compare.html) |
| 6 | **资金约束（3,000 元）** | 1/2 资金做保证金、复利、无手数上限 | 3,000 → **58,580 元**（年化 28.8%，回撤 58.5%） | [capital_report.html](output/capital_report.html) |
| 7 | **保证金比例扫描** | 10%~50% 保证金占用对比 | 比例只是杠杆，效率不变 | [margin_cap_sweep.html](output/margin_cap_sweep.html) |
| 8 | **30 万实盘计划（V2）** | 30% 保证金 + 200 手上限 | 30 万 → **167 万**（年化 15.8%，回撤 40.9%） | [trading_plan_300k.html](output/trading_plan_300k.html) |
| 9 | **80% 回撤预算** | 50% 保证金 + 1200 手上限 | 30 万 → **638 万**（年化 29.8%，回撤 42.9%） | [dd80_plan.html](output/dd80_plan.html) |
| 10 | **V2+ × PB 分位闸门** | 加「PB 5 年分位 < 60%」才开仓 | 轮数 101→70，回撤 48.1%→27.5% | [v2p_optimize.html](output/v2p_optimize.html) |
| 11 | **执行计划 plan_pb60（当前主方案）** | 分位闸门 + 50% 保证金、无手数上限 | 30 万 → **977.9 万**（年化 34.6%，回撤 42.9%） | [plan_pb60.html](output/plan_pb60.html) |

---

## 4. 核心策略详解

### 4.1 V0：30 天滚动

- **开仓**：每月到期日收盘，卖出最接近标的收盘价的认沽（ATM），同时买入低 0.1 元的那一档认沽；
- **平仓**：持有 30 个自然日后收盘平仓；
- **结果**：141 轮、单组累计 +3,619 元、胜率 58.9%、盈亏比 0.85、利润因子 1.21。

报告：[backtest_report.html](output/backtest_report.html)

### 4.2 持有到期

同样开仓，但一直持有到到期日、按内在价值结算：

- 142 轮、单组累计 **+9,047 元**、胜率 70.4%、盈亏比 0.59、利润因子 1.40；
- 比 30 天滚动多赚 5,400 元/组——**最后一周的时间价值是主要利润来源**，但风险也集中在这一周。

报告：[backtest_report_expiry.html](output/backtest_report_expiry.html) ｜ 对比：[strategy_compare.html](output/strategy_compare.html)

### 4.3 V2：到期前 6 个交易日平仓（推荐基础版）

- 只改一处：不再持有到期，而是在到期前第 6 个交易日收盘平仓；
- 142 轮、单组 **+9,908 元**、胜率 65.5%、盈亏比 0.90、利润因子 1.71、最差单轮 −751 元；
- 相比持有到期多赚 861 元/组，且避开了到期周的 gamma 风险。

报告：[strategy_upgrade.html](output/strategy_upgrade.html)

### 4.4 V2+：权利金过滤

在 V2 之上加一条：**权利金 / 价差宽度 ≥ 30%** 才开仓。

- 101 轮、单组 +9,163 元、胜率 66.3%、盈亏比 1.01、利润因子 1.99；
- 轮数少了 29%，但每轮期望更高、回撤更小——这是后面所有版本的地基。

报告：[strategy_upgrade.html](output/strategy_upgrade.html)

### 4.5 资金约束与仓位管理

| 版本 | 期末资金 | 年化 | 最大回撤 | 报告 |
|---|---|---|---|---|
| 3,000 元起步，1/2 资金做保证金 | 58,580 | 28.8% | 58.5% | [capital_report.html](output/capital_report.html) |
| 30 万，V2，30% 保证金 + 200 手上限 | 1,674,544 | 15.8% | 40.9% | [trading_plan_300k.html](output/trading_plan_300k.html) |
| 30 万，50% 保证金 + 1200 手上限 | 6,384,668 | 29.8% | 42.9% | [dd80_plan.html](output/dd80_plan.html) |

保证金比例扫描（10%~50%）显示：年化/回撤比恒定在 0.53~0.57，**比例只放大杠杆、不改善效率**。[margin_cap_sweep.html](output/margin_cap_sweep.html)

### 4.6 执行计划 plan_pb60（当前主方案）

在 dd80 之上加**估值闸门**：

| 项目 | 规则 |
|---|---|
| 策略 | 卖 ATM 认沽 1 张 + 买低 0.1 元认沽 1 张 |
| 节奏 | 每月到期日收盘开仓，到期前第 6 个交易日收盘平仓 |
| 闸门 | 开仓日上证50 PB 的 **5 年滚动分位 < 60%** 才开，否则空仓 |
| 仓位 | 组数 = ⌊50% × 资金 ÷ 1,000⌋，无手数上限 |
| 费用 | 2.5 元/张/边 |

**回测（30 万，2015-03 ~ 2026-11）**

| 指标 | 数值 |
|---|---|
| 期末资金 | **9,778,835 元**（+3,159.6%） |
| 年化 | **34.6%**（含 63% 的空仓时间） |
| 最大回撤 | 42.9%（2,030,018 元） |
| 轮数 / 胜率 | 70 / 72.9% |
| 平均 / 最大手数 | 1,335 / 4,423 |
| 最差单轮 | −1,605,582 元（2024-08-28） |

**当前状态**：上证50 PB = 1.26，5 年分位 71.7% > 60% → 2026-12-23 空仓，下一个观察日 2027-01-27。

报告：[plan_pb60.html](output/plan_pb60.html) ｜ dd80 口径交割单：[dd80_statement.html](output/dd80_statement.html) / [dd80_statement.xlsx](output/dd80_statement.xlsx)

---

## 5. 衍生与增强研究

### 5.1 每月第四个星期三的涨跌统计

2005-02 ~ 2026-10 共 261 个周期（140 涨 / 121 跌）；期权时代（2015 起）141 个周期 78 涨 / 63 跌，平均绝对波动 4.23%、中位数 3.13%。

报告：[monthly_wednesday_move.html](output/monthly_wednesday_move.html)

### 5.2 隐含波动率（QVIX 与自建 ATM IV）

- QVIX：2015-02 ~ 2026-11，2,851 行，第三方、有 5~7 天延迟；
- 自建 30 日 ATM IV：从全链收盘价反解 Black-Scholes，2,864 行，覆盖到最新交易日；
- 两者相关性 **0.973**，自建比 QVIX 低约 1.2pp；
- 均值 19.8%、中位 17.6%、p10 12.8%、p90 29.3%。

报告：[iv_report.html](output/iv_report.html)

### 5.3 马丁格尔（跌破买腿就翻倍移仓）

5% 初始仓位，跌破买腿行权价就整体平仓、翻倍重开，上限 50% 保证金。30 万 → 45.5 万（年化 3.6%），**最大回撤 35.6%、最差单月 −7.3 万**；41 个移仓月合计 −25 万。

报告：[martingale_report.html](output/martingale_report.html)

### 5.4 铁蝶式

卖 ATM 认沽+认购、买两侧 0.1 元翅膀，保证金 2,000/组，扫描 10%~80% 保证金：

- 年化 1.1%~6.8%，回撤 9.7%~64.6%，**年化/回撤恒为 0.11**；
- 权利金几乎等于 6 天后的平仓成本（11,368 vs 10,759），策略本身没有稳定边际。

报告：[butterfly_report.html](output/butterfly_report.html)

### 5.5 PB 高位改卖认购价差（测试，不推荐）

PB≥60% 时不空仓、改卖熊市认购价差：年化 30.0% → 30.1%，**回撤 42.9% → 62.9%**。认购腿 105 轮累计 **−2,570 元/组**，本身是负期望。

报告：[switch_report.html](output/switch_report.html)

### 5.6 PB 高位改做备兑（测试，不推荐）

PB≥60% 的 31 个月改成「买 510050 + 卖 ATM 认购」：期末 639 万 vs 基准 638 万，**几乎没有区别**；31 轮合计赚 16.9 万，但早期回撤拖累复利、让认沽部分少赚 16.2 万。

报告：[covered_report.html](output/covered_report.html) ｜ 交割单：[covered_statement.xlsx](output/covered_statement.xlsx)

### 5.7 空仓期做国债逆回购（推荐叠加）

把闲置资金（空仓月 + 持仓期未占用保证金）拿去做 GC001，年化按 2% 估算：

- 期末 638 万 → **708 万**（+70 万），年化 29.8% → 30.9%，回撤反而略降到 42.6%；
- 不改变任何交易规则，纯「闲置资金管理」收益。

报告：[repo_report.html](output/repo_report.html)

### 5.8 空仓期逐日探测 PB 分位（测试，不推荐）

闸门关闭时不等下一个到期日、每天探测分位：年化 34.6% → 35.1%，但**回撤 42.9% → 47.1%**；多做的 6 轮里 4 轮亏损，靠 1 轮 +90 万翻正。

报告：[daily_gate_report.html](output/daily_gate_report.html)

### 5.9 闸门改成 PB 绝对值（测试，不推荐）

- PB<1.2：31 轮，年化 16.1%，回撤 37.2%（vs 分位闸门 70 轮、34.6%）；
- 根因：上证50 的 PB 中枢持续漂移（2015 年 1.53 → 2024 年 1.14），固定阈值的含义每年都不同；
- PB<1.1 更极端：11.7 年只放行 7 轮、全部盈利，样本太薄。

报告：[pb_abs_gate.html](output/pb_abs_gate.html) ｜ [pb11_sweep.html](output/pb11_sweep.html)（PB<1.1 的 50%~90% 仓位扫描）

### 5.10 混合策略（PB<1.1 深价值加仓 + 分位闸门）

- **价格台阶**（跌 0.5%/1%/1.5% 加到 80%）：期末 **1,150.8 万**、年化 36.4%、回撤 42.9%；
- **PB 台阶**（<1.10→50%、<1.05→60%…）：期末 1,057.7 万、年化 35.5%；
- 关键发现：上证50 的 PB 从未跌破 1.00，70%/80% 两档在样本里从未触发。

报告：[hybrid_report.html](output/hybrid_report.html) ｜ [pb_ladder_compare.html](output/pb_ladder_compare.html) ｜ 交割单：[hybrid_statement.xlsx](output/hybrid_statement.xlsx) / [pb_ladder_statement.xlsx](output/pb_ladder_statement.xlsx)

### 5.11 持仓周期与空仓期的标的价格统计

| 统计 | 文件 |
|---|---|
| 每个持仓周期的 ETF 开高低收 | [plan_pb60_period_ohlc.html](output/plan_pb60_period_ohlc.html) |
| 周期内 open−low 分布 | [open_low_dist.html](output/open_low_dist.html) |
| 周期内 close−low 分布（与策略盈亏相关 −0.73） | [close_low_dist.html](output/close_low_dist.html) |
| 空仓期（69 段、占 63% 时间）的 OHLC 与分布 | [idle_period.html](output/idle_period.html) |
| 每轮「盈利价差额」= 开仓价差 − 平仓价差（含 ECharts 折线图与分布） | [profit_gap.html](output/profit_gap.html) |
| 每轮「开仓权利金获得额」= ATM − ATM−0.1 的开仓价差（含折线图、分布与逐年均值） | [entry_premium.html](output/entry_premium.html) |

**要点**：持仓期平均涨 1.39%、61% 上涨；长空仓期平均 **−0.136 元、仅 40% 上涨**——估值闸门系统性地避开了弱势月份（2015 年 −37%、2021 年 −14% 的下跌全程空仓）。

### 5.12 空窗期逐日探测（测试，不推荐）

正常条件不满足时不空仓，改为逐日探测「PB 分位 < 70% 且权利金/宽度 ≥ 40%」（你自己提的方案），平仓规则不变：

| 探测条件 | 轮数 | 其中探测 | 探测部分盈亏 | 期末资金 | 年化 | 最大回撤% |
|---|---|---|---|---|---|---|
| 不探测（基准） | 70 | 0 | – | 9,778,835 | 34.6% | 42.9% |
| PB<60% 且权利金≥30% | 109 | 40 | −3,028,536 | 3,752,426 | 24.0% | 56.2% |
| PB<60% 且权利金≥40% | 78 | 9 | −1,786,998 | 9,313,467 | 34.0% | 43.0% |
| PB<70% 且权利金≥30% | 122 | 53 | −2,405,675 | 2,424,856 | 19.5% | 57.4% |
| **PB<70% 且权利金≥40%** | 84 | 15 | **−2,402,633** | 5,936,496 | 29.0% | 48.8% |

- 15 笔探测只有 **33% 胜率**（5 胜 10 负），最差两笔 2025-12-08（−137 万）、2026-04-30（−72 万）；
- **"权利金 ≥ 40%" 挑中的恰恰是最危险的月份**：权利金高 = IV 高 = 市场恐慌时，此时卖认沽等于在下跌中途接货；
- 四种组合无一例外都亏，最好的（PB<60% 且权利金≥40%）也只有 931 万，仍低于不探测的 978 万。

报告：[probe_report.html](output/probe_report.html) ｜ 交割单：[probe_statement.xlsx](output/probe_statement.xlsx)

### 5.13 低权利金探测（对照，同样不推荐）

把探测条件反过来：**PB 分位 < 70% 且权利金/宽度 ≤ 30%**（IV 低位时才补仓）：

| 探测条件 | 探测笔数 | 胜率 | 均盈 | 均亏 | 盈亏比 | 探测累计 | 期末资金 | 最大回撤% |
|---|---|---|---|---|---|---|---|---|
| 低权利金 ≤30% | 49 | 69.4% | 169,996 | −436,117 | 0.39 | −761,903 | 6,614,148 | 55.8% |
| 低权利金 ≤25% | 46 | 69.6% | 117,555 | −261,674 | 0.45 | +98,327 | 6,455,367 | 57.6% |
| 高权利金 ≥40%（5.12） | 15 | 33.3% | 165,481 | −323,004 | 0.51 | −2,402,633 | 5,936,496 | 48.8% |

- **胜率 69% 却不赚钱**：盈亏比只有 0.39，期望 ≈ −1.8 万/笔；
- 49 笔里 3 笔单笔亏超 80 万（2023-11-24、2026-02-27、2023-02-23），吃掉其余 46 笔的全部利润；
- 高权利金与低权利金是两种互补的失败方式：一个胜率 33%、一个胜率 69%，**都不赚钱**；
- 这也印证了闸门的价值：它挡掉的月份，无论贵还是便宜，都不是好的卖权时点。

报告：[probeL_report.html](output/probeL_report.html) ｜ 交割单：[probeL_statement.xlsx](output/probeL_statement.xlsx)

---

## 6. 已验证无效的改动

| 改动 | 结果 | 结论 |
|---|---|---|
| 卖 0.05/0.10 元虚值 | 单组 4,660 / 1,498 元 | 不如 ATM |
| 价差加宽到 0.15 / 0.20 元 | 单组 10,537 / 10,503 元，回撤 5,787 / 6,385 | 收益靠放大风险换 |
| 趋势过滤（MA60/120/200） | 单组 4,281~4,916 元 | 不如不过滤 |
| 提前到 3 天平仓 | 单组 6,327 元 | 6 天最优 |
| 铁蝶式 | 年化 1.1%~6.8% | 边际太薄 |
| 认购价差替代空仓 | 回撤 42.9%→62.9% | 负期望 |
| 备兑替代空仓 | 与空仓几乎无差 | 公平定价、无溢价 |
| 逐日探测闸门 | 回撤 42.9%→47.1% | 提前入场接的是下跌 |
| 空窗期探测（PB<70% 且权利金≥40%） | 探测 15 笔亏 240 万、胜率 33% | 高权利金=高 IV=恐慌月，追波动率没有优势 |
| 固定 PB 阈值 | 年化 16.1% | PB 中枢漂移，阈值失效 |
| 估值 + 动态调仓 | 年化 13.7%、回撤 29.7% | 不如固定仓位 |

---

## 7. 常用查询

~~~sql
-- 前复权收盘价（回测用）
SELECT trade_date, close_qfq FROM etf_daily ORDER BY trade_date;

-- 某个月到期的全部合约
SELECT security_id, symbol, side, strike, list_date, expiry_date
FROM option_contract WHERE expiry_month = '2024-06' ORDER BY side, strike;

-- 某天全市场期权收盘价（按到期月/行权价排成 T 型报价）
SELECT c.expiry_month, c.side, c.strike, d.close, d.volume
FROM option_daily d JOIN option_contract c USING(security_id)
WHERE d.trade_date = '2024-06-21'
ORDER BY c.expiry_month, c.strike, c.side;

-- 隐含波动率与估值
SELECT trade_date, ROUND(iv30*100,2) AS iv_pct FROM iv_atm ORDER BY trade_date DESC LIMIT 5;
SELECT trade_date, pe_ttm, pb FROM index_valuation ORDER BY trade_date DESC LIMIT 5;

-- 用分红事件自己算复权（校验用）
SELECT trade_date, close, adj_factor, cum_dividend FROM etf_daily LIMIT 10;
~~~

---

## 8. 目录结构与复现

~~~
510050_options.sqlite          最终数据库
README.md                      本文档
examples.sql                   常用查询
scripts/
  common.py                    HTTP session / 重试 / JSONL 断点续传
  step1_etf.py                 ETF 日K线 + 分红拆分表
  step2_contracts.py           逐日扫描上交所，重建 5,098 个合约元数据
  step3_bars.py                抓取全部合约日K线 + 清洗 + 拉平
  step4_build_db.py            组装 SQLite
  step5_qc.py                  独立质量核验
  step6_iv.py                  QVIX 下载 + 自建 ATM IV
  step7_valuation.py           上证50 PE/PB（月频）

  backtest.py                  认沽牛市价差回测引擎（闸门/过滤/到期前平仓）
  capital_sim.py               资金约束与复利模拟
  render_report.py / compare_report.py / render_upgrade.py   基础报告
  capital_sim / capital_sweep / render_capital / render_sweep  资金与仓位
  plan_pb60.py / render_pb60.py   执行计划
  martingale.py / butterfly.py / covered.py   另类策略
  repo.py / switch.py / daily_gate.py / pb_abs_gate.py / pb11_sweep.py
  hybrid.py / hybrid_pb.py / hybrid_statement.py   混合策略
raw/                           中间数据（jsonl / csv.gz）与 QC 报告
output/                        回测结果（HTML / CSV / JSON）
~~~

**重建数据库**

~~~bash
cd scripts
python3 step1_etf.py && python3 step2_contracts.py && python3 step3_bars.py \
  && python3 step4_build_db.py && python3 step5_qc.py
python3 step6_iv.py && python3 step7_valuation.py
~~~

**重跑策略**

~~~bash
cd scripts
python3 plan_pb60.py && python3 render_pb60.py          # 主方案执行计划
python3 backtest.py --rule to-expiry --exit-before 6 --min-credit-ratio 0.30   # V2+
~~~

抓取端全部支持断点续传（JSONL 追加），中断后重跑不会重复请求。

---

## 9. 免责声明

- 所有回测均为**历史数据上的事后模拟**，按收盘价成交、只计手续费、**未计滑点与冲击成本**；
- 期权数据来自第三方免费源，虽经多重校验，仍可能存在个别缺失或异常；
- 策略结论仅供研究，不构成投资建议。估值闸门、仓位参数等均基于单一样本，实盘前请自行验证。

