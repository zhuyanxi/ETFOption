# -*- coding: utf-8 -*-
"""Bull-put-spread rolling backtest on 510050 options.

Strategy (per round)
--------------------
1. enter at the close of the current roll date;
2. pick the nearest expiry whose last trading day is still after the planned
   exit date (i.e. "到期日 > 30天"的最近合约);
3. sell the ATM put, buy the put whose strike is 0.1 lower, one contract each;
4. hold exactly N days (calendar by default) and close at the close, then roll.

Usage
-----
    python3 backtest.py --start 2015-03-02 --end 2026-11-27
    python3 backtest.py --start 2020-01-02 --end 2025-12-31 --hold-days 30 --hold-basis trading
"""
import argparse
import csv
import datetime as dt
import json
import os
import sqlite3
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT_DIR = os.path.join(ROOT, "output")
CONTRACT_UNIT = 10000          # 份/张 for an unadjusted 50ETF option contract
PRICE_LOOKBACK = 10            # trading days to look back for a missing close


# --------------------------------------------------------------------------- data
def load_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    calendar = sorted(etf)

    contracts = [dict(r) for r in con.execute(
        "SELECT * FROM option_contract WHERE side='P' ORDER BY expiry_date, strike")]

    prices = defaultdict(dict)
    for r in con.execute("SELECT security_id, trade_date, close FROM option_daily "
                         "WHERE close IS NOT NULL AND qc_flag!='close_missing'"):
        prices[r["security_id"]][r["trade_date"]] = r["close"]

    divs = {r["event_date"]: r["cash_per_share"] for r in
            con.execute("SELECT event_date, cash_per_share FROM etf_dividend "
                        "WHERE event_type='dividend' AND status='effective'")}
    con.close()
    return etf, calendar, contracts, prices, divs


def trading_index(calendar):
    return {d: i for i, d in enumerate(calendar)}


def next_trading_day(calendar, idx, d):
    """first trading day >= d"""
    i = idx.get(d)
    if i is not None:
        return d
    lo, hi = 0, len(calendar) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if calendar[mid] < d:
            lo = mid + 1
        else:
            hi = mid
    return calendar[lo]


# ------------------------------------------------------------------------ engine
class Backtest:
    def __init__(self, start, end, hold_days=30, hold_basis="calendar", width=0.1,
                 lookback=PRICE_LOOKBACK, fee=0.0, rule="rolling", strike_offset=0.0,
                 min_credit_ratio=0.0, trend_ma=0, exit_before=0, gate=None):
        self.etf, self.calendar, self.contracts, self.prices, self.divs = load_db()
        self.idx = trading_index(self.calendar)
        self.start = start
        self.end = end
        self.hold_days = hold_days
        self.hold_basis = hold_basis
        self.width = width
        self.lookback = lookback
        self.fee = fee
        self.rule = rule            # rolling = 固定持有 N 天; to_expiry = 持有到到期日
        self.strike_offset = strike_offset       # 短腿行权价 = 最接近 (标的 - offset) 的档位
        self.min_credit_ratio = min_credit_ratio  # 权利金 / 价差宽度 的最小值
        self.trend_ma = trend_ma                 # >0: 仅在收盘价高于 N 日均线时开仓
        self.exit_before = exit_before           # >0: 到期前 N 个交易日平仓
        self.gate = gate                         # 可选: gate(entry_date) -> bool, False 则跳过该月
        self.unit_cache = {}

        # 预计算均线 (只用开仓日及之前的数据)
        self.ma = {}
        if self.trend_ma:
            arr = [(d, self.etf[d]) for d in self.calendar]
            s = 0.0
            for i in range(len(arr)):
                s += arr[i][1]
                if i >= self.trend_ma:
                    s -= arr[i - self.trend_ma][1]
                if i >= self.trend_ma - 1:
                    self.ma[arr[i][0]] = s / self.trend_ma

        # only puts that ever have a price
        self.puts = [c for c in self.contracts if self.prices.get(c["security_id"])]
        self.by_exp = defaultdict(list)
        for c in self.puts:
            self.by_exp[c["expiry_date"]].append(c)

    # ---------- helpers
    def planned_exit(self, entry):
        """(planned exit trading day, clamped flag)"""
        if self.hold_basis == "trading":
            i = self.idx[entry] + self.hold_days
            if i >= len(self.calendar):
                return self.calendar[-1], True
            return self.calendar[i], False
        d = (dt.date.fromisoformat(entry) + dt.timedelta(days=self.hold_days)).isoformat()
        if d > self.calendar[-1]:
            return self.calendar[-1], True
        return next_trading_day(self.calendar, self.idx, d), False

    def contract_unit(self, c, date):
        """份/张. 分红调整后合约单位会同步放大, 用 初始行权价/调整后行权价 复原。"""
        if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
            return CONTRACT_UNIT
        if date < c["adjust_date"]:
            return CONTRACT_UNIT
        key = c["security_id"]
        if key not in self.unit_cache:
            self.unit_cache[key] = CONTRACT_UNIT * (c["strike"] / c["strike_after_adjust"])
        return self.unit_cache[key]

    def strike_on(self, c, date):
        """该交易日适用的行权价(分红调整后合约会变)."""
        if c["is_adjusted"] and c["adjust_date"] and date >= c["adjust_date"] and c["strike_after_adjust"]:
            return c["strike_after_adjust"]
        return c["strike"]

    def price(self, sid, date, allow_stale=True):
        """收盘价; 若无成交则回溯最近 lookback 个交易日。返回 (price, is_stale)。"""
        p = self.prices.get(sid, {})
        if date in p:
            return p[date], False
        if not allow_stale:
            return None, False
        i = self.idx.get(date)
        if i is None:
            return None, False
        for k in range(1, self.lookback + 1):
            if i - k < 0:
                break
            d = self.calendar[i - k]
            if d in p:
                return p[d], True
        return None, False

    # ---------- one round
    def pick_legs(self, entry, planned_exit):
        S = self.etf[entry]
        # nearest expiry strictly after the planned exit date, with contracts
        # already listed on the entry date
        for exp in sorted(self.by_exp):
            if exp <= planned_exit:
                continue
            cands = []
            for c in self.by_exp[exp]:
                if c["list_date"] > entry or c["expiry_date"] < entry:
                    continue
                px, stale = self.price(c["security_id"], entry)
                if px is None:
                    continue
                # 分红调整过的合约, 开仓日实际挂牌的行权价是调整后的
                cands.append((c, px, stale, self.strike_on(c, entry)))
            if len(cands) >= 2:
                return exp, cands, S
        return None, [], S

    def run(self):
        rounds, daily = [], defaultdict(float)
        self._last_entry = ""
        entry = next_trading_day(self.calendar, self.idx, self.start)
        end = self.end
        last_day = self.calendar[-1]

        guard = 0
        while entry <= end:
            guard += 1
            if guard > 5000:
                break
            if self.rule == "to-expiry":
                # 最近到期且尚未到期的合约
                planned_exit, clamped = entry, False
            else:
                planned_exit, clamped = self.planned_exit(entry)
            exp, cands, S = self.pick_legs(entry, planned_exit)
            if not cands:
                break

            # 短腿行权价: 距离 (标的 - strike_offset) 最近的档位 (offset=0 即 ATM)
            target = S - self.strike_offset
            atm_c, atm_px, atm_stale, k1 = min(cands, key=lambda x: abs(x[3] - target))
            lowers = [x for x in cands if x[3] < k1 - 1e-9]
            if not lowers:
                entry = exp if (self.rule == "to-expiry" and exp) else planned_exit
                if entry <= self._last_entry:
                    break
                self._last_entry = entry
                continue
            k2_c, k2_px, k2_stale, k2 = min(lowers, key=lambda x: abs(x[3] - (k1 - self.width)))

            # 两条腿的合约单位(分红调整过的合约会变)
            us_in = self.contract_unit(atm_c, entry)
            ul_in = self.contract_unit(k2_c, entry)
            credit = atm_px - k2_px                                  # 权利金(元/份)
            credit_yuan = atm_px * us_in - k2_px * ul_in             # 权利金(元)
            width_yuan = k1 * us_in - k2 * ul_in

            # 过滤器 1: 趋势 (收盘价站上 N 日均线才卖)
            if self.trend_ma:
                ma = self.ma.get(entry)
                if ma is None or S <= ma:
                    entry = exp if (self.rule == "to-expiry" and exp) else planned_exit
                    if entry <= self._last_entry:
                        break
                    self._last_entry = entry
                    continue

            # 过滤器 2: 权利金太薄不做 (权利金/价差宽度)
            if self.min_credit_ratio and credit_yuan < self.min_credit_ratio * width_yuan:
                entry = exp if (self.rule == "to-expiry" and exp) else planned_exit
                if entry <= self._last_entry:
                    break
                self._last_entry = entry
                continue

            # 过滤器 3: 外部条件 (估值 / 隐含波动率等)
            if self.gate is not None and not self.gate(entry):
                entry = exp if (self.rule == "to-expiry" and exp) else planned_exit
                if entry <= self._last_entry:
                    break
                self._last_entry = entry
                continue

            exit_date = exp if self.rule == "to-expiry" else planned_exit
            if self.rule == "to-expiry" and self.exit_before and exit_date == exp:
                j = self.idx.get(exp)
                if j is not None:
                    exit_date = self.calendar[max(0, j - self.exit_before)]
            truncated = clamped
            if exit_date > end:
                exit_date = self._last_trading_on_or_before(end)
                truncated = True
            if exit_date > last_day:
                exit_date = last_day
                truncated = True
            if exit_date <= entry:
                break

            settled = [0, 0]
            trade_dev = None
            if self.rule == "to-expiry" and not truncated and exit_date == exp:
                # 到期日按结算价(内在价值)了结: 期权临近到期时最后成交价常常偏离内在价值
                S_T = self.etf.get(exit_date)
                if S_T is None:
                    break
                exit_short = max(0.0, self.strike_on(atm_c, exit_date) - S_T)
                exit_long = max(0.0, self.strike_on(k2_c, exit_date) - S_T)
                # 记录当日"最后成交价差"与内在价值的偏差, 用来说明为什么不按最后成交价结算
                t1 = self.prices.get(atm_c["security_id"], {}).get(exit_date)
                t2 = self.prices.get(k2_c["security_id"], {}).get(exit_date)
                trade_dev = round(abs((t1 - t2) - (exit_short - exit_long)), 6)                     if (t1 is not None and t2 is not None) else None
                settled = [1, 1]
                st1 = st2 = 0
            else:
                exit_short, st1 = self.price(atm_c["security_id"], exit_date)
                exit_long, st2 = self.price(k2_c["security_id"], exit_date)
                if exit_short is None or exit_long is None:
                    # 合约在平仓日无价 -> 用最近可得
                    exit_short, st1 = self.price(atm_c["security_id"], exit_date, True)
                    exit_long, st2 = self.price(k2_c["security_id"], exit_date, True)
            if exit_short is None or exit_long is None:
                break

            cost = exit_short - exit_long      # 平仓价差成本 (元/份)
            us_out = self.contract_unit(atm_c, exit_date)
            ul_out = self.contract_unit(k2_c, exit_date)
            cost_yuan = exit_short * us_out - exit_long * ul_out  # 平仓净付出(元)
            n_trades = 2 + (0 if settled[0] else 1) + (0 if settled[1] else 1)
            fee_yuan = self.fee * n_trades                     # 开仓 2 笔 + 平仓(成交)笔数; 到期交割不计平仓费
            gross_yuan = credit_yuan - cost_yuan
            pnl_yuan = gross_yuan - fee_yuan
            # 最大亏损出现在标的价格归零时
            risk = max(1e-9, k1 * us_in - k2 * ul_in - credit_yuan)
            i0, i1 = self.idx[entry], self.idx[exit_date]
            round_daily = [[entry, 0.0]]      # 本轮逐日累计盈亏(元/张), 供资金曲线使用
            cum_round = 0.0
            rounds.append({
                "_daily": round_daily,
                "entry_date": entry, "exit_date": exit_date, "expiry_date": exp,
                "expiry_days": (dt.date.fromisoformat(exp) - dt.date.fromisoformat(entry)).days,
                "days": (dt.date.fromisoformat(exit_date) - dt.date.fromisoformat(entry)).days,
                "underlying": S, "underlying_exit": self.etf.get(exit_date),
                "atm_strike": k1, "long_strike": k2,
                "width": round(k1 - k2, 4),
                "short_id": atm_c["security_id"], "short_symbol": atm_c["symbol"],
                "long_id": k2_c["security_id"], "long_symbol": k2_c["symbol"],
                "short_adj": atm_c["is_adjusted"], "long_adj": k2_c["is_adjusted"],
                "unit_short_in": us_in, "unit_short_out": us_out,
                "unit_long_in": ul_in, "unit_long_out": ul_out,
                "credit_yuan": round(credit_yuan, 2), "cost_yuan": round(cost_yuan, 2),
                "width_off_grid": int(abs((k1 - k2) - self.width) > 0.01),
                "entry_short": atm_px, "entry_long": k2_px, "credit": round(credit, 6),
                "exit_short": exit_short, "exit_long": exit_long, "cost": round(cost, 6),
                "pnl_per_share": round(credit - cost, 6),
                "gross_pnl_yuan": round(gross_yuan, 2),
                "fee_yuan": round(fee_yuan, 2),
                "pnl_yuan": round(pnl_yuan, 2),
                "risk_yuan": round(risk, 2),
                "return_on_risk": round(pnl_yuan / risk, 6) if risk > 0 else None,
                "trade_dev": trade_dev,
                "settled_short": settled[0], "settled_long": settled[1],
                "settled": int(any(settled)),
                "stale_entry": int(atm_stale or k2_stale),
                "stale_exit": int(st1 or st2),
                "truncated": int(truncated),
            })

            # ---- daily mark to market (元) ----
            prev_val = credit_yuan
            settle_val = (exit_short * us_out - exit_long * ul_out) \
                if (self.rule == "to-expiry" and not truncated and exit_date == exp) else None
            for i in range(i0 + 1, i1 + 1):
                d = self.calendar[i]
                if i == i1 and settle_val is not None:
                    val = settle_val          # 到期日按结算价盯市, 与逐轮盈亏口径一致
                else:
                    ps, _ = self.price(atm_c["security_id"], d)
                    pl, _ = self.price(k2_c["security_id"], d)
                    if ps is None or pl is None:
                        continue
                    val = (ps * self.contract_unit(atm_c, d)
                           - pl * self.contract_unit(k2_c, d))
                daily[d] += prev_val - val
                cum_round += prev_val - val
                round_daily.append([d, round(cum_round, 2)])
                prev_val = val
            if self.fee:
                daily[self.calendar[i1]] -= fee_yuan

            if truncated:
                break
            # 到期前提前平仓时, 下一轮仍从该到期日之后开始, 避免重复开同一个合约
            entry = exp if (self.rule == "to-expiry" and self.exit_before) else exit_date

        return rounds, daily

    def _last_trading_on_or_before(self, d):
        i = self.idx.get(d)
        if i is not None:
            return d
        lo, hi = 0, len(self.calendar) - 1
        best = None
        while lo <= hi:
            mid = (lo + hi) // 2
            if self.calendar[mid] <= d:
                best = self.calendar[mid]
                lo = mid + 1
            else:
                hi = mid - 1
        return best


# ------------------------------------------------------------------------ stats
def summarize(rounds, daily, params):
    pnls = [r["pnl_yuan"] for r in rounds]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    total = sum(pnls)

    dates = sorted(daily)
    cum, peak, dd, curve = 0.0, 0.0, 0.0, []
    for d in dates:
        cum += daily[d]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
        curve.append((d, round(cum, 2)))

    daily_vals = [daily[d] for d in dates]
    n_pos = sum(1 for v in daily_vals if v > 0)
    n_neg = sum(1 for v in daily_vals if v < 0)

    # streaks
    max_win_streak = max_loss_streak = cur = 0
    for p in pnls:
        if p > 0:
            cur = cur + 1 if cur > 0 else 1
            max_win_streak = max(max_win_streak, cur)
        elif p < 0:
            cur = cur - 1 if cur < 0 else -1
            max_loss_streak = max(max_loss_streak, -cur)
        else:
            cur = 0

    yearly = defaultdict(lambda: {"rounds": 0, "pnl": 0.0, "wins": 0})
    for r in rounds:
        y = r["entry_date"][:4]
        yearly[y]["rounds"] += 1
        yearly[y]["pnl"] += r["pnl_yuan"]
        yearly[y]["wins"] += 1 if r["pnl_yuan"] > 0 else 0
    for y in yearly.values():
        y["pnl"] = round(y["pnl"], 2)
        y["win_rate"] = round(y["wins"] / y["rounds"], 4) if y["rounds"] else None

    monthly = defaultdict(float)
    for d, v in daily.items():
        monthly[d[:7]] += v

    return {
        "params": params,
        "rounds": len(rounds),
        "total_pnl": round(total, 2),
        "total_fee": round(sum(r.get("fee_yuan", 0) for r in rounds), 2),
        "gross_pnl": round(sum(r.get("gross_pnl_yuan", r["pnl_yuan"]) for r in rounds), 2),
        "avg_pnl": round(total / len(rounds), 2) if rounds else None,
        "win_rate": round(len(wins) / len(rounds), 4) if rounds else None,
        "avg_win": round(sum(wins) / len(wins), 2) if wins else None,
        "avg_loss": round(sum(losses) / len(losses), 2) if losses else None,
        "profit_loss_ratio": round((sum(wins) / len(wins)) / abs(sum(losses) / len(losses)), 4)
        if wins and losses else None,
        "gross_profit": round(sum(wins), 2),
        "gross_loss": round(sum(losses), 2),
        "profit_factor": round(sum(wins) / abs(sum(losses)), 4) if losses else None,
        "best_round": round(max(pnls), 2) if pnls else None,
        "worst_round": round(min(pnls), 2) if pnls else None,
        "max_drawdown": round(dd, 2),
        "max_win_streak": max_win_streak,
        "max_loss_streak": max_loss_streak,
        "avg_days": round(sum(r["days"] for r in rounds) / len(rounds), 2) if rounds else None,
        "avg_return_on_risk": round(sum(r["return_on_risk"] for r in rounds if r["return_on_risk"] is not None)
                                  / max(1, sum(1 for r in rounds if r["return_on_risk"] is not None)), 4) if rounds else None,
        "daily": {
            "days": len(dates), "start": dates[0] if dates else None, "end": dates[-1] if dates else None,
            "avg": round(sum(daily_vals) / len(daily_vals), 2) if daily_vals else None,
            "std": round((sum((v - sum(daily_vals) / len(daily_vals)) ** 2 for v in daily_vals)
                          / len(daily_vals)) ** 0.5, 2) if daily_vals else None,
            "best": round(max(daily_vals), 2) if daily_vals else None,
            "worst": round(min(daily_vals), 2) if daily_vals else None,
            "positive_days": n_pos, "negative_days": n_neg,
            "positive_ratio": round(n_pos / len(daily_vals), 4) if daily_vals else None,
        },
        "stale_entry_rounds": sum(r["stale_entry"] for r in rounds),
        "stale_exit_rounds": sum(r["stale_exit"] for r in rounds),
        "truncated_rounds": sum(r["truncated"] for r in rounds),
        "yearly": {y: yearly[y] for y in sorted(yearly)},
        "equity_curve": curve,
        "monthly": {m: round(v, 2) for m, v in sorted(monthly.items())},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2015-03-02")
    ap.add_argument("--end", default="2026-11-27")
    ap.add_argument("--hold-days", type=int, default=30)
    ap.add_argument("--hold-basis", choices=["calendar", "trading"], default="calendar")
    ap.add_argument("--width", type=float, default=0.1)
    ap.add_argument("--fee", type=float, default=0.0, help="手续费, 元/张/边")
    ap.add_argument("--rule", choices=["rolling", "to-expiry"], default="rolling",
                    help="rolling=固定持有N天后平仓; to-expiry=持有到到期日")
    ap.add_argument("--strike-offset", type=float, default=0.0, help="短腿行权价相对标的的下移幅度(元)")
    ap.add_argument("--min-credit-ratio", type=float, default=0.0, help="权利金/价差宽度 的最小值, 低于则空仓")
    ap.add_argument("--trend-ma", type=int, default=0, help="只在收盘价高于 N 日均线时开仓")
    ap.add_argument("--exit-before", type=int, default=0, help="到期前 N 个交易日平仓")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    bt = Backtest(args.start, args.end, args.hold_days, args.hold_basis, args.width,
                  fee=args.fee, rule=args.rule, strike_offset=args.strike_offset,
                  min_credit_ratio=args.min_credit_ratio, trend_ma=args.trend_ma,
                  exit_before=args.exit_before)
    rounds, daily = bt.run()
    for r in rounds:
        r.pop("_daily", None)          # 逐日序列不写入 CSV
    params = vars(args)
    summary = summarize(rounds, daily, params)

    if args.out:
        tag = args.out
    elif args.rule == "to-expiry":
        tag = f"bt_exp_{args.start}_{args.end}"
    else:
        tag = f"bt_{args.start}_{args.end}_{args.hold_days}d_{args.hold_basis}"
    with open(os.path.join(OUT_DIR, f"{tag}_rounds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rounds[0].keys()) if rounds else [])
        w.writeheader()
        w.writerows(rounds)
    with open(os.path.join(OUT_DIR, f"{tag}_daily.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trade_date", "pnl_yuan", "cum_pnl"])
        cum = 0.0
        for d in sorted(daily):
            cum += daily[d]
            w.writerow([d, round(daily[d], 2), round(cum, 2)])
    with open(os.path.join(OUT_DIR, f"{tag}_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "rounds": rounds,
                   "daily": {d: round(v, 2) for d, v in sorted(daily.items())}},
                  f, ensure_ascii=False, indent=1)

    print(f"rounds={len(rounds)} total_pnl={summary['total_pnl']:,.0f} "
          f"win_rate={summary['win_rate']} profit_loss_ratio={summary['profit_loss_ratio']} "
          f"max_dd={summary['max_drawdown']:,.0f}")
    print("first round:", rounds[0] if rounds else None)
    print("last  round:", rounds[-1] if rounds else None)
    print("tag:", tag)
    return tag


if __name__ == "__main__":
    main()
