# -*- coding: utf-8 -*-
"""Step 6: 数据集 QC (完整性/逻辑一致性/双源交叉校验) -> 399101/QC_REPORT.md"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _399101_common import OUT, RAW, log, save_json

L = []


def p(s=""):
    print(s)
    L.append(s)


def main():
    p("# 399101 数据集 QC 报告")
    p()
    p("生成时间: " + pd.Timestamp.now().isoformat(timespec="seconds"))
    p()

    # ---------------- index
    p("## 1. 指数日K (399101_kline.parquet)")
    idx = pq.read_table(os.path.join(OUT, "399101_kline.parquet")).to_pandas()
    p(f"- 行数: {len(idx):,}; 区间: {idx.trade_date.min()} ~ {idx.trade_date.max()}")
    p(f"- 重复日期: {int(idx.trade_date.duplicated().sum())}; "
      f"缺失值: {int(idx.isna().sum().sum() - idx.pct_chg.isna().sum() - idx.amplitude.isna().sum())} (首行 pct/amplitude 正常为空)")
    bad = idx[(idx.low > idx[["open", "close", "high"]].min(axis=1)) |
              (idx.high < idx[["open", "close", "low"]].max(axis=1))]
    p(f"- OHLC 逻辑异常行: {len(bad)}")
    pct = idx.pct_chg.dropna()
    p(f"- 日涨跌幅: min={pct.min():.2f}% max={pct.max():.2f}% "
      f"(超过±11%的天数={(pct.abs() > 11).sum()})")
    p()
    p("### 1.1 双源交叉校验 (新浪 KLC vs 腾讯行情)")
    qc = json.load(open(os.path.join(RAW, "index_kline_qc.json"), encoding="utf-8"))
    p(f"- 新浪: {qc['sina_bars']:,} 根 {qc['sina_range'][0]}~{qc['sina_range'][1]}; "
      f"腾讯: {qc['tencent_bars']:,} 根 {qc['tencent_range'][0]}~{qc['tencent_range'][1]}")
    p(f"- 共同交易日: {qc['common_dates']:,}; 仅新浪有: {qc.get('n_dates_only_in_sina')} 天 "
      f"(2005-06-08~2005-11-30, 腾讯无此段历史); 仅腾讯有: {qc.get('n_dates_only_in_tencent')} 天")
    p(f"- 收盘价相对偏差: p50={qc['close_rel_diff_p50']:.2e}, "
      f"p99={qc['close_rel_diff_p99']:.2e}, max={qc['close_rel_diff_max']:.4%}")
    p(f"- 成交量比值(新浪股/腾讯手/100): p50={qc['volume_ratio_p50']:.4f}, "
      f"max={qc['volume_ratio_max']:.4f}")
    p(f"- 新浪零成交量交易日已用腾讯数据补全: {qc.get('volume_patched_days')}")
    p("- 说明: 2011-12-13/14/15 两源收盘价存在 0.1%~0.5% 差异、2011-02-24 腾讯成交量疑为异常, "
      "均以新浪为准")
    p()

    # ---------------- stocks
    p("## 2. 成分股日K (399101_stocks_kline.parquet)")
    st = pq.read_table(os.path.join(OUT, "399101_stocks_kline.parquet")).to_pandas()
    p(f"- 行数: {len(st):,}; 股票数: {st.stock_code.nunique()}")
    p(f"- 区间: {st.trade_date.min()} ~ {st.trade_date.max()}")
    g = st.groupby("stock_code").agg(n=("trade_date", "size"),
                                     start=("trade_date", "min"),
                                     end=("trade_date", "max"))
    p(f"- 每股K线数: min={g.n.min()}, p25={g.n.quantile(.25):.0f}, "
      f"median={g.n.median():.0f}, p75={g.n.quantile(.75):.0f}, max={g.n.max()}")
    p(f"- 结束日 < 2026-11-01 的股票数: {(g['end'] < pd.Timestamp('2026-11-01').date()).sum()}")
    p(f"- 重复(stock_code,trade_date): {int(st.duplicated(['stock_code', 'trade_date']).sum())}")
    bad = st[(st.low > st[["open", "close", "high"]].min(axis=1)) |
             (st.high < st[["open", "close", "low"]].max(axis=1))]
    p(f"- OHLC 逻辑异常行: {len(bad)}")
    p(f"- 成交量为0行: {(st.volume <= 0).sum()}; 成交额为0行: {(st.amount <= 0).sum()}")
    pct = st.pct_chg.dropna()
    p(f"- 复权日涨跌幅: min={pct.min():.2f}% max={pct.max():.2f}%; "
      f"超过±11%的行数={(pct.abs() > 11).sum()} (股改/重组复牌、新股首日等无涨跌幅限制日, 正常)")
    ext = st[st.pct_chg.abs() > 11].sort_values("pct_chg", ascending=False)
    top = ext.head(3)
    p("- 极端涨跌幅示例: " + "; ".join(
        f"{r.stock_code} {r.stock_name} {r.trade_date} {r.pct_chg:+.1f}%" for r in top.itertuples()))
    p(f"- hfq_factor 范围: {st.hfq_factor.min():.4f} ~ {st.hfq_factor.max():.4f}")
    p(f"- qfq_factor 范围: {st.qfq_factor.min():.6f} ~ {st.qfq_factor.max():.6f}")
    # 口径验证: 后复权因子单调不减; 前复权序列最后一个 bar 应等于不复权价 (前复权基准=最新)
    mono = st.sort_values(["stock_code", "trade_date"]).groupby("stock_code").hfq_factor.apply(
        lambda x: bool((x.diff().dropna() >= -1e-9).all()))
    p(f"- 每股 hfq_factor 单调不减: {int(mono.sum())}/{len(mono)} 只通过")
    last = st.sort_values("trade_date").groupby("stock_code").tail(1)
    err = (last.close_qfq - last.close).abs() / last.close
    p(f"- 每股最新一根 bar 的 close_qfq vs close 最大相对误差: {err.max():.2e} (前复权基准=最新价)")
    p()

    # 与 akshare 独立实现交叉校验 (抽样)
    p("### 2.1 与 akshare 独立实现交叉校验 (前复权/后复权)")
    try:
        import akshare as ak
        codes = ["002001", "002415", "002594", "003040", "002050"]
        for code in codes:
            try:
                q = ak.stock_zh_a_daily(symbol="sz" + code, adjust="qfq")
                h = ak.stock_zh_a_daily(symbol="sz" + code, adjust="hfq")
            except Exception as e:  # noqa: BLE001
                p(f"- {code}: akshare 获取失败 {e}")
                continue
            mine = st[st.stock_code == code].set_index("trade_date")
            q["date"] = pd.to_datetime(q["date"]).dt.date
            h["date"] = pd.to_datetime(h["date"]).dt.date
            q = q.set_index("date"); h = h.set_index("date")
            common = mine.index.intersection(q.index)
            dq = (mine.loc[common, "close_qfq"] - q.loc[common, "close"]).abs()
            dh = (mine.loc[common, "close_hfq"] - h.loc[common, "close"]).abs()
            p(f"- {code}: n={len(common)} qfq_close 最大差异={dq.max():.4f} "
              f"(中位={dq.median():.4f}); hfq_close 最大差异={dh.max():.4f} (中位={dh.median():.4f}) "
              f"(akshare 价格四舍五入到 0.01, 差异应 ≤ 0.01)")
    except Exception as e:  # noqa: BLE001
        p(f"- akshare 交叉校验跳过: {e}")
    p()

    # ---------------- financials
    p("## 3. 财务报表 (financials/)")
    fin_files = sorted(glob.glob(os.path.join(OUT, "financials", "*.parquet")))
    fin_stats = {}
    for fp in fin_files:
        df = pq.read_table(fp).to_pandas()
        name = os.path.basename(fp)
        date_col = "REPORT_DATE" if "REPORT_DATE" in df.columns else "REPORTDATE"
        dates = pd.to_datetime(df[date_col], errors="coerce")
        n_stocks = df.stock_code.nunique()
        rtype = "REPORT_TYPE" if "REPORT_TYPE" in df.columns else "DATATYPE"
        types = df[rtype].value_counts().to_dict() if rtype in df.columns else {}
        p(f"- {name}: rows={len(df):,} cols={len(df.columns)} stocks={n_stocks} "
          f"期数={dates.min().date()}~{dates.max().date()} "
          f"报告期数={dates.nunique()}")
        p(f"    - 类型分布: " + ", ".join(f"{k}={v}" for k, v in list(types.items())[:8]))
        fin_stats[name] = {"rows": len(df), "stocks": int(n_stocks),
                           "cols": len(df.columns),
                           "start": str(dates.min().date()), "end": str(dates.max().date()),
                           "periods": int(dates.nunique())}
    cons = pd.read_csv(os.path.join(OUT, "399101_constituents.csv"), dtype={"stock_code": str})
    p(f"- 成分股 {len(cons)} 只; 财报中出现的股票数: "
      + ", ".join(f"{os.path.basename(f)}={pq.read_table(f, columns=['stock_code']).to_pandas().stock_code.nunique()}"
                  for f in fin_files))
    p()

    with open(os.path.join(OUT, "QC_REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    save_json(os.path.join(RAW, "qc_stats.json"), fin_stats)
    log("QC report written: %s", os.path.join(OUT, "QC_REPORT.md"))


if __name__ == "__main__":
    main()