# -*- coding: utf-8 -*-
"""399101 中小综指增强策略 —— 数据加载 / PIT 财报 / 因子快照 公共库."""
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "399101")
OUT = os.path.join(ROOT, "output")
CACHE = os.path.join(DATA, "_raw", "enh")
os.makedirs(CACHE, exist_ok=True)

START = "2009-01-01"
END = "2026-12-01"
TRADING_DAYS = 244


# ---------------------------------------------------------------- 基础行情
def load_calendar():
    idx = pq.read_table(os.path.join(DATA, "399101_kline.parquet")).to_pandas()
    idx["trade_date"] = pd.to_datetime(idx["trade_date"])
    return idx.set_index("trade_date").sort_index()


def load_pivots(refresh=False):
    """宽表: close_hfq/open_hfq/close/open/amount/volume/present (index=交易日, columns=代码)."""
    cache = os.path.join(CACHE, "pivots.pkl")
    if os.path.exists(cache) and not refresh:
        return pd.read_pickle(cache)
    cols = ["stock_code", "trade_date", "open", "close", "open_hfq", "close_hfq",
            "amount", "volume"]
    main = os.path.join(DATA, "399101_stocks_kline.parquet")
    if os.path.exists(main):
        df = pq.read_table(main, columns=cols).to_pandas()
    else:
        # 总表已被按年拆分, 从 stocks_kline_by_year/ 逐文件读取
        import glob
        import pyarrow.dataset as pads
        files = sorted(glob.glob(os.path.join(DATA, "stocks_kline_by_year",
                                              "399101_stocks_kline_*.parquet")))
        df = pads.dataset(files, format="parquet").to_table(columns=cols).to_pandas()
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    cal = load_calendar().index
    out = {}
    for name in ("open", "close", "open_hfq", "close_hfq", "amount", "volume"):
        w = df.pivot(index="trade_date", columns="stock_code", values=name)
        out[name] = w.reindex(cal)
    out["present"] = out["close"].notna()
    for name in ("open", "close", "open_hfq", "close_hfq"):
        out[name + "_ff"] = out[name].ffill()
    pd.to_pickle(out, cache)
    return out


def load_shares():
    """历史流通股本宽表 (date x code, 股), 按交易日前向填充."""
    df = pq.read_table(os.path.join(DATA, "stocks_float_shares.parquet")).to_pandas()
    df["change_date"] = pd.to_datetime(df["change_date"])
    wide = df.pivot_table(index="change_date", columns="stock_code",
                          values="float_shares", aggfunc="last")
    cal = load_calendar().index
    wide = wide.reindex(wide.index.union(cal)).sort_index().ffill().reindex(cal)
    return wide


# ---------------------------------------------------------------- PIT 财报
def _ttm_grid(grid, is_flow=True):
    """累计值 -> TTM 网格 (行=代码, 列=连续报告期 period=year*4+q-1)."""
    periods = np.arange(grid.columns.min(), grid.columns.max() + 1)
    arr = grid.reindex(columns=periods).values.astype("float64")
    out = arr.copy()
    if is_flow:
        qmap = (periods % 4) + 1
        for j in range(len(periods)):
            q = qmap[j]
            if q == 4:
                continue
            if j >= 4 and j - q >= 0:
                out[:, j] = arr[:, j] + arr[:, j - q] - arr[:, j - 4]
            else:
                out[:, j] = np.nan
    return pd.DataFrame(out, index=grid.index, columns=periods)


def _shift4(grid):
    return grid.shift(axis=1, periods=4)


def _grid(df, col):
    return df.pivot_table(index="stock_code", columns="period", values=col, aggfunc="last")


def _fetch_fin():
    fin = os.path.join(DATA, "financials")
    ind = pq.read_table(os.path.join(fin, "399101_key_indicators.parquet"),
                        columns=["stock_code", "REPORTDATE", "NOTICE_DATE", "BASIC_EPS",
                                 "BPS", "WEIGHTAVG_ROE", "XSMLL",
                                 "TOTAL_OPERATE_INCOME", "PARENT_NETPROFIT"]).to_pandas()
    ind = ind.rename(columns={"REPORTDATE": "report_date", "NOTICE_DATE": "notice_ind",
                              "BASIC_EPS": "eps_ytd", "TOTAL_OPERATE_INCOME": "rev_ytd_ind",
                              "PARENT_NETPROFIT": "np_ytd_ind", "BPS": "bps",
                              "WEIGHTAVG_ROE": "roe_ytd", "XSMLL": "gpm"})
    inc = pq.read_table(os.path.join(fin, "399101_income_statement.parquet"),
                        columns=["stock_code", "REPORT_DATE", "NOTICE_DATE",
                                 "TOTAL_OPERATE_INCOME", "PARENT_NETPROFIT"]).to_pandas()
    inc = inc.rename(columns={"REPORT_DATE": "report_date", "NOTICE_DATE": "notice_inc",
                              "TOTAL_OPERATE_INCOME": "rev_ytd", "PARENT_NETPROFIT": "np_ytd"})
    bal = pq.read_table(os.path.join(fin, "399101_balance_sheet.parquet"),
                        columns=["stock_code", "REPORT_DATE", "NOTICE_DATE", "TOTAL_ASSETS",
                                 "TOTAL_LIABILITIES", "TOTAL_PARENT_EQUITY",
                                 "TOTAL_EQUITY"]).to_pandas()
    bal = bal.rename(columns={"REPORT_DATE": "report_date", "NOTICE_DATE": "notice_bal",
                              "TOTAL_ASSETS": "assets", "TOTAL_LIABILITIES": "liabilities",
                              "TOTAL_PARENT_EQUITY": "equity", "TOTAL_EQUITY": "equity_tot"})
    cf = pq.read_table(os.path.join(fin, "399101_cashflow_statement.parquet"),
                       columns=["stock_code", "REPORT_DATE", "NOTICE_DATE",
                                "NETCASH_OPERATE"]).to_pandas()
    cf = cf.rename(columns={"REPORT_DATE": "report_date", "NOTICE_DATE": "notice_cf",
                            "NETCASH_OPERATE": "ocf_ytd"})
    for d in (ind, inc, bal, cf):
        d["report_date"] = pd.to_datetime(d["report_date"], errors="coerce")
    ind = ind[ind.report_date.notna()]
    inc = inc[inc.report_date.notna()]
    bal = bal[bal.report_date.notna()]
    cf = cf[cf.report_date.notna()]
    # 每张表去重 (同股同期保留最后一条)
    for d in (ind, inc, bal, cf):
        d.sort_values("report_date", inplace=True)
        d.drop_duplicates(["stock_code", "report_date"], keep="last", inplace=True)
    df = ind.merge(inc, on=["stock_code", "report_date"], how="outer") \
            .merge(bal, on=["stock_code", "report_date"], how="outer") \
            .merge(cf, on=["stock_code", "report_date"], how="outer")
    # 名称冲突的 notice 列合并: 优先财报公告日
    notice = df["notice_inc"]
    for c in ("notice_bal", "notice_cf", "notice_ind"):
        notice = notice.fillna(df[c])
    df["notice_date"] = pd.to_datetime(notice, errors="coerce")
    df["rev_ytd"] = df["rev_ytd"].fillna(df["rev_ytd_ind"])
    df["np_ytd"] = df["np_ytd"].fillna(df["np_ytd_ind"])
    df["year"] = df["report_date"].dt.year
    df["q"] = df["report_date"].dt.month // 3
    df["q"] = df["q"].replace(0, np.nan)
    df = df[df["q"].notna()]
    df["q"] = df["q"].astype(int)
    df["period"] = df["year"] * 4 + (df["q"] - 1)
    df = df.sort_values(["stock_code", "period"]).drop_duplicates(
        ["stock_code", "report_date"], keep="last")
    return df


def load_reports(refresh=False):
    """PIT 财报指标表: 每行 = 股票 × 报告期, 含可得日期 avail_date 与衍生因子原始值."""
    cache = os.path.join(CACHE, "reports.pkl")
    if os.path.exists(cache) and not refresh:
        return pd.read_pickle(cache)
    df = _fetch_fin()

    grids = {}
    for col, flow in (("rev_ytd", True), ("np_ytd", True), ("ocf_ytd", True),
                      ("eps_ytd", True), ("assets", False), ("liabilities", False),
                      ("equity", False), ("bps", False), ("gpm", False), ("roe_ytd", False)):
        if col not in df.columns:
            continue
        g = _grid(df, col)
        grids[col] = _ttm_grid(g) if flow else g.reindex(
            columns=np.arange(g.columns.min(), g.columns.max() + 1))

    periods = grids["rev_ytd"].columns
    out = {}
    rev_ttm = grids["rev_ytd"]
    np_ttm = grids["np_ytd"]
    ocf_ttm = grids["ocf_ytd"]
    eps_ttm = grids["eps_ytd"]
    equity = grids["equity"]
    assets = grids["assets"]
    liab = grids["liabilities"]
    bps = grids["bps"]
    gpm = grids["gpm"]
    roe_ytd = grids["roe_ytd"]

    out["rev_ttm"] = rev_ttm.stack()
    out["np_ttm"] = np_ttm.stack()
    out["ocf_ttm"] = ocf_ttm.stack()
    out["eps_ttm"] = eps_ttm.stack()
    out["bps"] = bps.stack()
    out["gpm"] = gpm.stack()
    out["roe_ytd"] = roe_ytd.stack()
    out["assets"] = assets.stack()
    out["liab"] = liab.stack()
    out["equity"] = equity.stack()
    out["rev_ttm_prev"] = _shift4(rev_ttm).stack()
    out["np_ttm_prev"] = _shift4(np_ttm).stack()
    out["equity_prev"] = _shift4(equity).stack()
    out["assets_prev"] = _shift4(assets).stack()

    long = pd.DataFrame(out).reset_index()
    long.columns = ["stock_code", "period"] + [c for c in long.columns[2:]]
    long["lever"] = long["liab"] / long["assets"]
    long["roe_ttm"] = long["np_ttm"] / ((long["equity"] + long["equity_prev"]) / 2.0)
    # 合理区间: 亏损/负权益时 ROE 失真
    long.loc[(long["equity"] <= 0) | (long["equity_prev"] <= 0), "roe_ttm"] = np.nan
    long["rev_g"] = long["rev_ttm"] / long["rev_ttm_prev"] - 1
    long["np_g"] = long["np_ttm"] / long["np_ttm_prev"] - 1
    long["asset_g"] = long["assets"] / long["assets_prev"] - 1
    long.loc[long["rev_ttm_prev"] <= 0, "rev_g"] = np.nan
    long.loc[long["np_ttm_prev"] <= 0, "np_g"] = np.nan
    # 每股口径: shares = equity / bps
    long["shares_est"] = np.where(long["bps"] > 0, long["equity"] / long["bps"], np.nan)
    long["sp_ttm"] = long["rev_ttm"] / long["shares_est"]
    long["cfp_ttm"] = long["ocf_ttm"] / long["shares_est"]

    # 可得日期
    rep = df[["stock_code", "period", "report_date", "notice_date"]].drop_duplicates(
        ["stock_code", "period"], keep="last")
    long = long.merge(rep, on=["stock_code", "period"], how="left")
    long["avail_date"] = long["notice_date"] + pd.Timedelta(days=1)
    # 公告日缺失的极端情况: 保守取报告期 + 120 天
    long["avail_date"] = long["avail_date"].fillna(long["report_date"] + pd.Timedelta(days=120))
    long = long.dropna(subset=["avail_date"])
    long = long[long["avail_date"] >= pd.Timestamp("2003-01-01")]
    long = long.sort_values(["stock_code", "avail_date"])
    long = long.drop_duplicates(["stock_code", "avail_date"], keep="last")
    long = long.reset_index(drop=True)
    # 部分字段做合理裁剪
    long["gpm"] = long["gpm"].clip(-100, 100)
    long["lever"] = long["lever"].clip(0, 5)
    pd.to_pickle(long, cache)
    return long


# ---------------------------------------------------------------- 调仓日
def rebalance_pairs(freq):
    """返回 [(信号日, 执行日)]; 信号日=周期最后交易日, 执行日=下一交易日."""
    cal = load_calendar().index
    cal = cal[(cal >= pd.Timestamp(START)) & (cal <= pd.Timestamp(END))]
    s = pd.Series(cal, index=cal)
    if freq == "M":
        grp = s.groupby([s.index.year, s.index.month]).last()
    elif freq == "W":
        iso = s.index.isocalendar()
        grp = s.groupby([iso.year, iso.week]).last()
    else:
        raise ValueError(freq)
    signals = pd.DatetimeIndex(sorted(grp.values))
    all_cal = load_calendar().index
    execs = []
    for d in signals:
        nxt = all_cal[all_cal > d]
        execs.append(nxt[0] if len(nxt) else pd.NaT)
    execs = pd.DatetimeIndex(execs)
    ok = execs.notna()
    return pd.DataFrame({"signal": signals[ok], "exec": execs[ok]})


# ---------------------------------------------------------------- 因子快照
FACTOR_COLS = ["size", "bp", "ep", "sp", "cfp", "roe", "gpm", "lever", "np_g", "rev_g"]


def build_snapshots(freq, refresh=False):
    cache = os.path.join(CACHE, f"snapshots_{freq}.pkl")
    if os.path.exists(cache) and not refresh:
        return pd.read_pickle(cache)
    piv = load_pivots()
    shares = load_shares()
    rep = load_reports()
    pairs = rebalance_pairs(freq)
    signals = pairs["signal"].values
    execs = pairs["exec"].values
    codes = list(piv["close"].columns)

    close_raw = piv["close"]
    open_hfq = piv["open_hfq"]
    amount = piv["amount"]
    present = piv["present"]

    # 上市天数 & 20 日均额
    first_pos = present.idxmax()  # 首个有行情日
    pos = pd.Series(np.arange(len(close_raw.index)), index=close_raw.index)
    listed = pd.DataFrame({c: pos - pos[first_pos[c]] for c in codes})
    listed = listed.reindex(pd.DatetimeIndex(signals)).fillna(0)
    amt20 = amount.rolling(20, min_periods=10).mean()

    px = close_raw.reindex(pd.DatetimeIndex(signals))
    cap = px * shares.reindex(pd.DatetimeIndex(signals))
    liq = amt20.reindex(pd.DatetimeIndex(signals))
    n_list = listed

    # 长表: (signal, code)
    nS, nC = px.shape
    snap = pd.DataFrame({
        "signal": np.repeat(signals, nC),
        "exec": np.repeat(execs, nC),
        "stock_code": np.tile(codes, nS),
        "close_raw": px.values.ravel(),
        "float_cap": cap.values.ravel(),
        "amt20": liq.values.ravel(),
        "listed": n_list.values.ravel(),
    })
    # PIT 财报: merge_asof
    rep2 = rep[["stock_code", "avail_date", "bps", "eps_ttm", "roe_ttm", "gpm",
                "lever", "np_g", "rev_g", "sp_ttm", "cfp_ttm", "np_ttm", "equity",
                "asset_g"]].sort_values("avail_date").copy()
    rep2["avail_date"] = pd.to_datetime(rep2["avail_date"]).astype("datetime64[ns]")
    snap = snap.sort_values("signal").reset_index(drop=True)
    snap["signal_ts"] = pd.to_datetime(snap["signal"]).astype("datetime64[ns]")
    merged = pd.merge_asof(snap.sort_values("signal_ts"), rep2,
                           left_on="signal_ts", right_on="avail_date",
                           by="stock_code", direction="backward")
    merged = merged.drop(columns=["signal_ts"])

    # 原始因子值 (方向: 数值越大越"好")
    m = merged
    m["size"] = -np.log(m["float_cap"].where(m["float_cap"] > 0))
    m["bp"] = m["bps"] / m["close_raw"]
    m["ep"] = m["eps_ttm"] / m["close_raw"]
    m["sp"] = m["sp_ttm"] / m["close_raw"]
    m["cfp"] = m["cfp_ttm"] / m["close_raw"]
    m["roe"] = m["roe_ttm"]
    m["np_g"] = m["np_g"]
    m["rev_g"] = m["rev_g"]
    m["lever"] = -m["lever"]
    # 前向收益: 执行日开盘 -> 下期执行日开盘
    start_px = open_hfq.reindex(pd.DatetimeIndex(execs))
    end_px = start_px.shift(-1)
    fwd = (end_px / start_px - 1.0)
    fwd_long = fwd.stack().rename("fwd_ret").reset_index()
    fwd_long.columns = ["exec", "stock_code", "fwd_ret"]
    fwd_long["exec"] = pd.to_datetime(fwd_long["exec"]).astype("datetime64[ns]")
    m["exec"] = pd.to_datetime(m["exec"]).astype("datetime64[ns]")
    m = m.merge(fwd_long, on=["exec", "stock_code"], how="left")
    # 交易可执行性: 执行日有开盘价
    tradable = open_hfq.reindex(pd.DatetimeIndex(execs)).notna().stack()
    tradable = tradable.rename("tradable").reset_index()
    tradable.columns = ["exec", "stock_code", "tradable"]
    tradable["exec"] = pd.to_datetime(tradable["exec"]).astype("datetime64[ns]")
    m = m.merge(tradable, on=["exec", "stock_code"], how="left")
    pd.to_pickle(m, cache)
    return m


# ---------------------------------------------------------------- 因子标准化与打分
def cs_z(s):
    """横截面 winsorize(1/99%) + zscore; 缺失值 -> 0."""
    s = s.astype(float)
    v = s.dropna()
    if len(v) < 20:
        return pd.Series(0.0, index=s.index)
    lo, hi = v.quantile(0.01), v.quantile(0.99)
    x = s.clip(lo, hi)
    mu, sd = x.mean(), x.std(ddof=0)
    if not sd or np.isnan(sd):
        return pd.Series(0.0, index=s.index)
    z = (x - mu) / sd
    return z.fillna(0.0)


def composite_score(snap_df, weights):
    """snap_df: 单个信号的横截面; 返回得分 Series (index=代码)."""
    score = None
    for f, w in weights.items():
        z = cs_z(snap_df.set_index("stock_code")[f])
        score = z * w if score is None else score + z * w
    return score


def eligible(snap_df, min_listed=250, min_amt=1e7, min_price=2.0):
    m = snap_df
    ok = (m["listed"] >= min_listed) & (m["amt20"] >= min_amt) & \
         (m["close_raw"] >= min_price) & (m["tradable"] == True) & m["fwd_ret"].notna()
    return m[ok]