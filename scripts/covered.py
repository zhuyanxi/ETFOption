# -*- coding: utf-8 -*-
"""dd80 + 备兑: PB>=60% 的月份改成 买 ETF + 卖 ATM 认购."""
import bisect
import datetime as dt
import json
import os
import sqlite3

import backtest as bt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC, MAX_LOTS = 300000.0, 1000.0, 2.5, 0.50, 1200
ETF_FEE = 0.0001          # 万分之一的 ETF 佣金
START, END = "2015-03-02", "2026-11-27"


def load():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    etf = {r["trade_date"]: r["close"] for r in
           con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    contracts = [dict(r) for r in con.execute("SELECT * FROM option_contract")]
    px = {}
    for sid, d, c in con.execute("SELECT security_id, trade_date, close FROM option_daily WHERE close IS NOT NULL"):
        px[(sid, d)] = c
    divs = [(r["event_date"], r["cash_per_share"]) for r in
            con.execute("SELECT event_date, cash_per_share FROM etf_dividend WHERE event_type='dividend' ORDER BY event_date")]
    pb = [r for r in con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    by_exp = {}
    for c in contracts:
        by_exp.setdefault(c["expiry_date"], []).append(c)
    return etf, by_exp, px, divs, pb


def strike_on(c, d):
    if c["is_adjusted"] and c["adjust_date"] and d >= c["adjust_date"] and c["strike_after_adjust"]:
        return c["strike_after_adjust"]
    return c["strike"]


def unit_on(c, d):
    if not c["is_adjusted"] or not c["adjust_date"] or not c["strike_after_adjust"]:
        return 10000.0
    return 10000.0 if d < c["adjust_date"] else 10000.0 * (c["strike"] / c["strike_after_adjust"])


def covered_call_slot(etf, by_exp, px, divs, entry, exp, exit_date):
    S0, S1 = etf[entry], etf[exit_date]
    cands = [(c, strike_on(c, entry)) for c in by_exp.get(exp, [])
             if c["side"] == "C" and c["list_date"] <= entry <= c["expiry_date"]]
    if not cands:
        return None
    call, K = min(cands, key=lambda x: abs(x[1] - S0))
    c0 = px.get((call["security_id"], entry))
    if c0 is None:
        return None
    c1 = px.get((call["security_id"], exit_date))
    if c1 is None:
        for k in range(1, 11):
            dd = sorted(etf)[sorted(etf).index(exit_date) - k]
            c1 = px.get((call["security_id"], dd))
            if c1 is not None:
                break
    if c1 is None:
        return None
    u0, u1 = unit_on(call, entry), unit_on(call, exit_date)
    div = sum(v for d, v in divs if entry < d <= exit_date)
    per_pnl = ((S1 - S0) + div) * 10000 + c0 * u0 - c1 * u1 - FEE * 2
    per_pnl -= ETF_FEE * (S0 + S1) * 10000
    # 逐日盯市 (每 10000 份)
    daily = []
    div_acc = 0.0
    for d in sorted(etf):
        if d <= entry or d > exit_date:
            continue
        div_acc = sum(v for ed, v in divs if entry < ed <= d)
        ct = px.get((call["security_id"], d))
        if ct is None:
            continue
        daily.append([d, ((etf[d] - S0) + div_acc) * 10000 + (c0 * u0 - ct * unit_on(call, d))])
    return {"K": K, "entry": entry, "exit": exit_date, "expiry": exp,
            "S0": S0, "S1": S1, "c0": c0, "c1": c1, "div": div,
            "pnl_per": round(per_pnl, 2), "daily": daily, "etf_ret": (S1 / S0 - 1)}


def pb_pct_fn(pb):
    dates = [r[0] for r in pb]; vals = [r[1] for r in pb]

    def f(d, w=60, mo=24):
        i = bisect.bisect_right(dates, d) - 1
        if i < 0 or vals[i] is None:
            return None
        hist = [v for v in vals[max(0, i - w + 1):i + 1] if v is not None]
        if len(hist) < mo:
            return None
        return sum(1 for v in hist if v < vals[i]) / len(hist)
    return f


def main():
    etf, by_exp, px, divs, pb = load()
    pct = pb_pct_fn(pb)
    gate = lambda d: (pct(d) if pct(d) is not None else 0.5) < 0.6

    allr, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE).run()
    gated, _ = bt.Backtest(START, END, rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=FEE, gate=gate).run()
    gdates = {r["entry_date"] for r in gated}
    comp = [r for r in allr if r["entry_date"] not in gdates]
    print("全部槽位 %d, 闸门内 %d, 备兑槽位 %d" % (len(allr), len(gated), len(comp)))

    cc = []
    for r in comp:
        c = covered_call_slot(etf, by_exp, px, divs, r["entry_date"], r["expiry_date"], r["exit_date"])
        if c:
            cc.append(c)
    print("可执行备兑 %d 轮" % len(cc))
    per = [c["pnl_per"] for c in cc]
    print("备兑单组: 累计 %.0f, 平均 %.0f, 胜率 %.1f%%, 平均标的涨跌 %.2f%%" %
          (sum(per), sum(per) / len(per), sum(1 for p in per if p > 0) / len(per) * 100,
           sum(c["etf_ret"] for c in cc) / len(cc) * 100))

    def sim(use_cc, cc_frac=0.5):
        cap = INITIAL
        eq = []
        rows = []
        for r in allr:
            d = r["entry_date"]
            if d in gdates:
                lots = min(int(FRAC * cap // MARGIN), MAX_LOTS)
                if lots < 1:
                    continue
                for dd, cum in r["_daily"]:
                    eq.append([dd, cap + lots * cum])
                pnl = lots * r["pnl_yuan"]
                rows.append({"entry": d, "exit": r["exit_date"], "kind": "put", "n": lots, "pnl": pnl})
                cap += pnl
            else:
                if not use_cc:
                    continue
                c = next((x for x in cc if x["entry"] == d), None)
                if c is None:
                    continue
                n = int(cc_frac * cap // (c["S0"] * 10000))
                if n < 1:
                    continue
                for dd, cum in c["daily"]:
                    eq.append([dd, cap + n * cum])
                pnl = n * c["pnl_per"]
                rows.append({"entry": d, "exit": c["exit"], "kind": "cc", "n": n, "pnl": pnl})
                cap += pnl
        peak, dd, ddp = INITIAL, 0.0, 0.0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        yrs = (dt.date.fromisoformat(allr[-1]["exit_date"]) - dt.date.fromisoformat(allr[0]["entry_date"])).days / 365.25
        return {"final": cap, "cagr": (cap / INITIAL) ** (1 / yrs) - 1, "dd": dd, "ddp": ddp,
                "rows": rows, "equity": eq, "years": yrs}

    out = {}
    for name, args in (("仅认沽(基准)", (False,)),
                       ("备兑 50%", (True, 0.5)),
                       ("备兑 100%", (True, 1.0))):
        s = sim(*args)
        out[name] = {k: v for k, v in s.items() if k not in ("rows", "equity")}
        out[name]["cc_rounds"] = sum(1 for x in s["rows"] if x["kind"] == "cc")
        print("%-12s 期末%10.0f 年化%6.1f%% 回撤%5.1f%% (%9.0f) 备兑轮数 %d" %
              (name, s["final"], s["cagr"] * 100, s["ddp"] * 100, s["dd"], out[name]["cc_rounds"]))
    json.dump({"summary": out,
               "cc_rounds": [{k: v for k, v in c.items() if k != "daily"} for c in cc],
               "eq_base": sim(False)["equity"],
               "eq_cc50": sim(True, 0.5)["equity"],
               "eq_cc100": sim(True, 1.0)["equity"]},
              open(os.path.join(OUT, "covered.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
