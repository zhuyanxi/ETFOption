# -*- coding: utf-8 -*-
"""Step 5: independent quality control of the finished database."""
import datetime as dt
import json
import os
import sqlite3
from collections import Counter

import requests

from common import RAW, ROOT, log

DB = os.path.join(ROOT, "510050_options.sqlite")
REPORT = os.path.join(RAW, "qc_report.txt")
lines = []


def out(*args):
    s = " ".join(str(a) for a in args)
    print(s)
    lines.append(s)


def q(con, sql, args=()):
    return con.execute(sql, args).fetchall()


def fourth_wednesday(year, month):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(2 - d.weekday()) % 7)
    return d + dt.timedelta(days=21)


def main():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    out("=" * 78)
    out("QC report for 510050_options.sqlite")
    out("generated at", dt.datetime.now().isoformat(timespec="seconds"))
    out("=" * 78)

    # ---------------------------------------------------------------- 1. ETF
    out("\n[1] ETF 日线 etf_daily")
    rows = q(con, "SELECT * FROM etf_daily ORDER BY trade_date")
    out(f"    rows={len(rows)}  {rows[0]['trade_date']} .. {rows[-1]['trade_date']}")
    dates = [r["trade_date"] for r in rows]
    out(f"    duplicate dates: {len(dates) - len(set(dates))}")
    bad_ohlc = [r["trade_date"] for r in rows
                if not (r["low"] <= min(r["open"], r["close"]) <= max(r["open"], r["close"]) <= r["high"])]
    out(f"    OHLC 逻辑异常: {len(bad_ohlc)}")
    factors = [r["adj_factor"] for r in rows]
    out(f"    adj_factor: first={factors[0]:.6f} last={factors[-1]:.6f} "
        f"monotonic={all(b >= a - 1e-12 for a, b in zip(factors, factors[1:]))}")
    jump_dates = [rows[i]["trade_date"] for i in range(1, len(rows))
                  if abs(factors[i] - factors[i - 1]) > 1e-12]
    div_dates = [r["event_date"] for r in q(
        con, "SELECT event_date FROM etf_dividend WHERE event_type='dividend' AND status='effective' ORDER BY event_date")]
    out(f"    复权因子变动日={len(jump_dates)}  已实施除息日={len(div_dates)}  完全一致={jump_dates == div_dates}")

    idx = {r["trade_date"]: i for i, r in enumerate(rows)}
    max_dev = 0.0
    for r in q(con, "SELECT * FROM etf_dividend WHERE event_type='dividend' AND status='effective' ORDER BY event_date"):
        i = idx.get(r["event_date"])
        if not i:
            out(f"    {r['event_date']} 除息日不是交易日!")
            continue
        prev_close = rows[i - 1]["close"]
        implied = prev_close * (1 - rows[i - 1]["adj_factor"] / rows[i]["adj_factor"])
        dev = abs(implied - r["cash_per_share"]) / r["cash_per_share"]
        max_dev = max(max_dev, dev)
    out(f"    除息日复权因子隐含分红 vs 公告分红: 最大相对偏差={max_dev*100:.4f}%")

    try:
        import akshare as ak
        sina = ak.fund_etf_hist_sina(symbol="sh510050")
        sina.columns = [c.lower() for c in sina.columns]
        sina["date"] = sina["date"].astype(str)
        m = {r["trade_date"]: r for r in rows}
        n_diff, maxdiff, worst = 0, 0.0, None
        for _, s in sina.iterrows():
            d = s["date"]
            if d not in m:
                continue
            for c in ("open", "high", "low", "close"):
                dv = abs(float(s[c]) - float(m[d][c]))
                if dv > 1e-9:
                    n_diff += 1
                    if dv > maxdiff:
                        maxdiff, worst = dv, (d, c, float(s[c]), float(m[d][c]))
        out(f"    与新浪(独立数据商)逐日比对: 共同交易日={len(m)}  不同点数={n_diff}  "
            f"最大价差={maxdiff:.6f} {worst}")
    except Exception as e:  # noqa: BLE001
        out(f"    新浪 ETF 比对失败: {e}")

    try:
        from common import EM_HEADERS, make_session, get_json
        sess = make_session()
        j = get_json(sess, "https://push2his.eastmoney.com/api/qt/stock/kline/get",
                     {"secid": "1.510050", "fields1": "f1", "fields2": "f51,f52,f53",
                      "klt": "101", "fqt": "1", "beg": "0", "end": "20500101", "lmt": "1000000"},
                     EM_HEADERS, timeout=30)
        em = {x.split(",")[0]: float(x.split(",")[2]) for x in j["data"]["klines"]}
        diffs = sorted(abs(em[r["trade_date"]] - r["close_adj"]) for r in rows if r["trade_date"] in em)
        out(f"    close_adj vs 东财 fqt=1(减法前复权): n={len(diffs)} max={diffs[-1]:.6f}")
    except Exception as e:  # noqa: BLE001
        out(f"    东财 fqt=1 比对失败: {e}")

    # ------------------------------------------------------------ 2. contract
    out("\n[2] 期权合约 option_contract")
    cons = q(con, "SELECT * FROM option_contract")
    out(f"    contracts={len(cons)}  side={dict(Counter(c['side'] for c in cons))}")
    out(f"    adjusted={sum(c['is_adjusted'] for c in cons)}  unadjusted={sum(1 for c in cons if not c['is_adjusted'])}")
    out(f"    has_price_data=0: {q(con, 'SELECT COUNT(*) FROM option_contract WHERE has_price_data=0')[0][0]}")
    out(f"    list_date>expiry_date: {q(con, 'SELECT COUNT(*) FROM option_contract WHERE list_date>expiry_date')[0][0]}")
    out(f"    adjusted 但 adjust_date 为空: {q(con, 'SELECT COUNT(*) FROM option_contract WHERE is_adjusted=1 AND adjust_date IS NULL')[0][0]}")
    out(f"    未调整但 adjust_date 非空: {q(con, 'SELECT COUNT(*) FROM option_contract WHERE is_adjusted=0 AND adjust_date IS NOT NULL')[0][0]}")

    cal = [r["trade_date"] for r in rows if r["trade_date"] >= "2015-02-09"]
    cal_set, cal_idx = set(cal), {d: i for i, d in enumerate(cal)}
    mismatch = []
    for c in cons:
        y, mo = map(int, c["expiry_month"].split("-"))
        d = fourth_wednesday(y, mo)
        for _ in range(10):
            if d.isoformat() in cal_set or d.isoformat() > cal[-1]:
                break
            d += dt.timedelta(days=1)
        if c["expiry_date"] != d.isoformat():
            mismatch.append((c["security_id"], c["expiry_month"], c["expiry_date"], d.isoformat()))
    out(f"    到期日 != 第四个星期三规则: {len(mismatch)}")

    bad_last = q(con, """SELECT COUNT(*) FROM option_contract c WHERE expiry_date < ? AND
                         last_risk_date != (SELECT p.trade_date FROM etf_daily p
                                            WHERE p.trade_date < c.expiry_date
                                            ORDER BY p.trade_date DESC LIMIT 1)""", (cal[-1],))[0][0]
    out(f"    已到期合约 last_risk_date != 到期日前一交易日: {bad_last}")

    bad_span = 0
    for c in cons:
        a, b = cal_idx.get(c["list_date"]), cal_idx.get(c["last_risk_date"])
        if a is None or b is None or (b - a + 1) != c["n_risk_days"]:
            bad_span += 1
    out(f"    list_date..last_risk_date 交易日数 != n_risk_days: {bad_span}")

    # adjusted strike should equal round(strike * (P_prev - d) / P_prev, 3)
    div_at = {r["event_date"]: r["cash_per_share"] for r in
              q(con, "SELECT event_date, cash_per_share FROM etf_dividend WHERE event_type='dividend'")}
    bad_adj, checked = [], 0
    for c in cons:
        if not c["is_adjusted"]:
            continue
        i = cal_idx.get(c["adjust_date"])
        if i is None or i == 0:
            bad_adj.append((c["security_id"], c["adjust_date"], "adjust_date not on calendar"))
            continue
        prev_date = cal[i - 1]
        prev_close = q(con, "SELECT close FROM etf_daily WHERE trade_date=?", (prev_date,))[0][0]
        d = div_at.get(c["adjust_date"])
        if d is None:
            bad_adj.append((c["security_id"], c["adjust_date"], "no dividend on that date"))
            continue
        expected = round(c["strike"] * (prev_close - d) / prev_close, 3)
        checked += 1
        if abs(expected - c["strike_after_adjust"]) > 0.0015:
            bad_adj.append((c["security_id"], c["strike"], c["strike_after_adjust"], expected,
                            prev_close, d))
    out(f"    调整后行权价校验: 已检查={checked} 不符={len(bad_adj)}")
    for b in bad_adj[:6]:
        out(f"      {b}")

    out("    按年份新挂牌合约数:")
    per_year = Counter(c["list_date"][:4] for c in cons)
    out("      " + "  ".join(f"{y}:{n}" for y, n in sorted(per_year.items())))

    # -------------------------------------------------------- 3. option bars
    out("\n[3] 期权日K线 option_daily")
    n, ncon, nmin, nmax = q(con, "SELECT COUNT(*), COUNT(DISTINCT security_id), MIN(trade_date), MAX(trade_date) FROM option_daily")[0]
    out(f"    rows={n} contracts={ncon} range={nmin} .. {nmax}")
    out(f"    duplicate (id,date): " + str(q(con, "SELECT COUNT(*) FROM (SELECT security_id,trade_date,COUNT(*) c FROM option_daily GROUP BY 1,2 HAVING c>1)")[0][0]))
    out(f"    qc_flag 分布: {dict((r[0] or 'ok', r[1]) for r in q(con, 'SELECT qc_flag, COUNT(*) FROM option_daily GROUP BY 1'))}")
    out(f"    交易日不在ETF日历中的行: " + str(q(con, "SELECT COUNT(*) FROM option_daily WHERE trade_date NOT IN (SELECT trade_date FROM etf_daily)")[0][0]))
    out(f"    K线日期超出挂牌区间的行: " + str(q(con, """SELECT COUNT(*) FROM option_daily d JOIN option_contract c USING(security_id)
                                                          WHERE d.trade_date < c.list_date OR d.trade_date > c.expiry_date""")[0][0]))
    out(f"    合约末根K线日期晚于到期日: " + str(q(con, "SELECT COUNT(*) FROM option_contract WHERE last_bar_date > expiry_date")[0][0]))
    out(f"    合约首根K线日期早于上市日: " + str(q(con, "SELECT COUNT(*) FROM option_contract WHERE first_bar_date < list_date")[0][0]))
    dist = [(r[0], r[1]) for r in q(con, """SELECT n_bars, COUNT(*) FROM option_contract
                                            WHERE has_price_data=1 GROUP BY 1 ORDER BY 1""")]
    out(f"    合约K线根数分布: min={dist[0]} max={dist[-1]}")
    out("    年度覆盖:")
    for y, nc, nb in q(con, """SELECT substr(trade_date,1,4) y, COUNT(DISTINCT security_id), COUNT(*)
                               FROM option_daily GROUP BY 1 ORDER BY 1"""):
        out(f"      {y}: contracts={nc:5d} bars={nb:7d}")

    # ------------------------------------------- 4. SSE cross check (前收盘)
    out("\n[4] 与上交所当日合约接口交叉验证 (SECURITY_CLOSEPX = 上一交易日收盘价)")
    try:
        h = {"Referer": "http://www.sse.com.cn/", "User-Agent": "Mozilla/5.0"}
        p = {"isPagination": "false", "expireDate": "", "securityId": "",
             "sqlId": "SSE_ZQPZ_YSP_GGQQZSXT_XXPL_DRHY_SEARCH_L"}
        res = requests.get("http://query.sse.com.cn/commonQuery.do", params=p, headers=h, timeout=30).json()["result"]
        sse = {r["SECURITY_ID"]: r for r in res if r["CONTRACT_ID"].startswith("510050")}
        last = q(con, "SELECT MAX(trade_date) FROM option_daily")[0][0]
        i = cal_idx[last]
        prev = cal[i - 1]
        dbpx = {r["security_id"]: r["close"] for r in
                q(con, "SELECT security_id, close FROM option_daily WHERE trade_date=?", (prev,))}
        diffs, missing = [], 0
        for sid, r in sse.items():
            px = float(r["SECURITY_CLOSEPX"])
            got = dbpx.get(sid)
            if got is None:
                missing += 1
                continue
            diffs.append((abs(got - px), sid, got, px))
        diffs.sort(reverse=True)
        out(f"    比对日={prev}  上交所挂牌合约={len(sse)}  库中缺K线={missing}  可比={len(diffs)}")
        if diffs:
            out(f"    完全一致={sum(1 for d in diffs if d[0] < 1e-9)}/{len(diffs)}  "
                f"差<0.0005={sum(1 for d in diffs if d[0] < 0.0005)}  最大差={diffs[0][0]:.6f}")
            if diffs[0][0] > 0.0005:
                for d in diffs[:5]:
                    out(f"      {d[1]}: 库{d[2]} vs 所{d[3]}")
    except Exception as e:  # noqa: BLE001
        out(f"    交叉验证失败: {e}")

    # ------------------------------- 5. adjusted contract continuity sample
    out("\n[5] 分红调整合约衔接抽样 (调整日前后K线)")
    for c in q(con, """SELECT * FROM option_contract WHERE is_adjusted=1
                       ORDER BY adjust_date DESC, expiry_month DESC LIMIT 3"""):
        lo = q(con, """SELECT trade_date, close FROM option_daily WHERE security_id=?
                        AND trade_date<=? ORDER BY trade_date DESC LIMIT 2""", (c["security_id"], c["adjust_date"]))
        hi = q(con, """SELECT trade_date, close FROM option_daily WHERE security_id=?
                        AND trade_date>? ORDER BY trade_date LIMIT 2""", (c["security_id"], c["adjust_date"]))
        out(f"    {c['security_id']} {c['symbol_initial']} -> {c['symbol']}  strike {c['strike']} -> {c['strike_after_adjust']}")
        out(f"       调整前: {[(r[0], r[1]) for r in lo]}   调整后: {[(r[0], r[1]) for r in hi]}")

    # --------------------------------------------------------------- summary
    out("\n[6] 表行数")
    for t in ("etf_daily", "etf_dividend", "option_contract", "option_daily", "data_dictionary", "meta"):
        out(f"    {t:16s} {q(con, f'SELECT COUNT(*) FROM {t}')[0][0]:>8d}")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    out(f"\nreport written to {REPORT}")
    con.close()


if __name__ == "__main__":
    main()
