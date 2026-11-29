# -*- coding: utf-8 -*-
"""dd80 + 备兑: 生成交割单 (xlsx/csv/json) 与汇总."""
import bisect
import csv
import datetime as dt
import json
import os
import sqlite3

import backtest as bt
import covered as CV

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC, MAX_LOTS, ETF_FEE = 300000.0, 1000.0, 2.5, 0.50, 1200, 0.0001


def main():
    etf, by_exp, px, divs, pb = CV.load()
    pct = CV.pb_pct_fn(pb)
    gate = lambda d: (pct(d) if pct(d) is not None else 0.5) < 0.6
    allr, _ = bt.Backtest(CV.START, CV.END, rule="to-expiry", exit_before=6,
                          min_credit_ratio=0.30, fee=FEE).run()
    gated, _ = bt.Backtest(CV.START, CV.END, rule="to-expiry", exit_before=6,
                           min_credit_ratio=0.30, fee=FEE, gate=gate).run()
    gdates = {r["entry_date"] for r in gated}

    con = sqlite3.connect(CV.DB)
    con.row_factory = sqlite3.Row
    meta = {r["security_id"]: dict(r) for r in
            con.execute("SELECT security_id, symbol, symbol_initial, contract_id, contract_id_initial, is_adjusted, adjust_date FROM option_contract")}
    con.close()

    def nm(c, d):
        init = c["is_adjusted"] and c["adjust_date"] and d < c["adjust_date"]
        return (c["symbol_initial"] if init else c["symbol"],
                c["contract_id_initial"] if init else c["contract_id"])

    cap = INITIAL
    trades, summary = [], []
    seq = 0
    for r in allr:
        d = r["entry_date"]
        if d in gdates:
            lots = min(int(FRAC * cap // MARGIN), MAX_LOTS)
            if lots < 1:
                continue
            sn, ln = meta[r["short_id"]], meta[r["long_id"]]
            s_name, s_code = nm(sn, d)
            l_name, l_code = nm(ln, d)
            xs_name, xs_code = nm(sn, r["exit_date"])
            xl_name, xl_code = nm(ln, r["exit_date"])
            legs = [(d, "卖出", "开仓", s_code, s_name, r["entry_short"], r["unit_short_in"]),
                    (d, "买入", "开仓", l_code, l_name, r["entry_long"], r["unit_long_in"]),
                    (r["exit_date"], "买入", "平仓", xs_code, xs_name, r["exit_short"], r["unit_short_out"]),
                    (r["exit_date"], "卖出", "平仓", xl_code, xl_name, r["exit_long"], r["unit_long_out"])]
            credit = cost = 0.0
            for (dd, side, oc, code, name, p, u) in legs:
                seq += 1
                amt = round(p * u * lots, 2)
                fee = round(FEE * lots, 2)
                cash = (amt if side == "卖出" else -amt) - fee
                if oc == "开仓":
                    credit += amt if side == "卖出" else -amt
                else:
                    cost += amt if side == "买入" else -amt
                trades.append({"序号": seq, "成交日": dd, "类型": "认沽价差", "合约代码": code,
                               "合约名称": name, "买卖": side, "开平": oc, "价格": round(p, 4),
                               "数量": lots, "单位": int(u), "成交金额": amt, "手续费": fee,
                               "资金变动": round(cash, 2), "轮次": len(summary) + 1})
            pnl = round(lots * r["pnl_yuan"], 2)
            summary.append({"轮次": len(summary) + 1, "类型": "认沽价差", "开仓日": d,
                            "平仓日": r["exit_date"], "标的开盘": r["underlying"],
                            "行权价": round(r["atm_strike"], 3), "数量": lots, "保证金": lots * MARGIN,
                            "权利金": round(credit, 2), "平仓成本": round(cost, 2),
                            "手续费": round(4 * FEE * lots, 2), "盈亏": pnl,
                            "开仓资金": round(cap, 2), "平仓后资金": round(cap + pnl, 2),
                            "收益率": round(pnl / cap, 6) if cap else 0})
            cap += pnl
        else:
            c = CV.covered_call_slot(etf, by_exp, px, divs, d, r["expiry_date"], r["exit_date"])
            if not c:
                continue
            n = int(FRAC * cap // (c["S0"] * 10000))
            if n < 1:
                continue
            shares = n * 10000
            # 买 ETF
            seq += 1
            fee_e = round(c["S0"] * shares * ETF_FEE, 2)
            trades.append({"序号": seq, "成交日": d, "类型": "备兑", "合约代码": "510050",
                           "合约名称": "上证50ETF", "买卖": "买入", "开平": "开仓",
                           "价格": round(c["S0"], 3), "数量": shares, "单位": 1,
                           "成交金额": round(c["S0"] * shares, 2), "手续费": fee_e,
                           "资金变动": round(-c["S0"] * shares - fee_e, 2), "轮次": len(summary) + 1})
            # 卖认购
            call = next(x for x in by_exp[r["expiry_date"]]
                        if x["side"] == "C" and abs(CV.strike_on(x, d) - c["K"]) < 1e-9 and x["list_date"] <= d)
            cn, cc = nm(meta[call["security_id"]], d)
            seq += 1
            amt = round(c["c0"] * 10000 * n, 2)
            trades.append({"序号": seq, "成交日": d, "类型": "备兑", "合约代码": cc,
                           "合约名称": cn, "买卖": "卖出", "开平": "开仓", "价格": round(c["c0"], 4),
                           "数量": n, "单位": 10000, "成交金额": amt, "手续费": round(FEE * n, 2),
                           "资金变动": round(amt - FEE * n, 2), "轮次": len(summary) + 1})
            # 分红
            if c["div"] > 0:
                seq += 1
                dv = round(c["div"] * shares, 2)
                trades.append({"序号": seq, "成交日": r["exit_date"], "类型": "备兑", "合约代码": "510050",
                               "合约名称": "上证50ETF 分红", "买卖": "收入", "开平": "持有",
                               "价格": round(c["div"], 4), "数量": shares, "单位": 1,
                               "成交金额": dv, "手续费": 0.0, "资金变动": dv,
                               "轮次": len(summary) + 1})
            # 卖出 ETF + 买回认购
            seq += 1
            fee_e = round(c["S1"] * shares * ETF_FEE, 2)
            trades.append({"序号": seq, "成交日": c["exit"], "类型": "备兑", "合约代码": "510050",
                           "合约名称": "上证50ETF", "买卖": "卖出", "开平": "平仓",
                           "价格": round(c["S1"], 3), "数量": shares, "单位": 1,
                           "成交金额": round(c["S1"] * shares, 2), "手续费": fee_e,
                           "资金变动": round(c["S1"] * shares - fee_e, 2),
                           "轮次": len(summary) + 1})
            seq += 1
            amt = round(c["c1"] * 10000 * n, 2)
            xcn, xcc = nm(meta[call["security_id"]], c["exit"])
            trades.append({"序号": seq, "成交日": c["exit"], "类型": "备兑", "合约代码": xcc,
                           "合约名称": xcn, "买卖": "买入", "开平": "平仓", "价格": round(c["c1"], 4),
                           "数量": n, "单位": 10000, "成交金额": amt, "手续费": round(FEE * n, 2),
                           "资金变动": round(-amt - FEE * n, 2), "轮次": len(summary) + 1})
            pnl = round(n * c["pnl_per"], 2)
            summary.append({"轮次": len(summary) + 1, "类型": "备兑", "开仓日": d,
                            "平仓日": c["exit"], "标的开盘": c["S0"],
                            "行权价": round(c["K"], 3), "数量": n, "保证金": 0,
                            "权利金": round(n * c["c0"] * 10000, 2),
                            "平仓成本": round(n * c["c1"] * 10000, 2),
                            "手续费": round(n * (2 * FEE + ETF_FEE * (c["S0"] + c["S1"]) * 10000), 2),
                            "盈亏": pnl, "开仓资金": round(cap, 2), "平仓后资金": round(cap + pnl, 2),
                            "收益率": round(pnl / cap, 6) if cap else 0})
            cap += pnl

    print("trades", len(trades), "rounds", len(summary), "final", round(cap))
    json.dump({"trades": trades, "summary": summary, "final": round(cap, 2)},
              open(os.path.join(OUT, "covered_statement.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "covered_statement.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0].keys()))
        w.writeheader(); w.writerows(trades)
    with open(os.path.join(OUT, "covered_rounds.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader(); w.writerows(summary)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    fill = PatternFill("solid", fgColor="F3EFE6")
    head = Font(bold=True)
    ws = wb.active; ws.title = "成交明细"
    cols = list(trades[0].keys())
    ws.append(cols)
    for c in range(1, len(cols) + 1):
        ws.cell(row=1, column=c).font = head
        ws.cell(row=1, column=c).fill = fill
        ws.cell(row=1, column=c).alignment = Alignment(horizontal="center")
    for t in trades:
        ws.append([t[c] for c in cols])
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = 22 if c in ("合约代码", "合约名称") else 11
        for row in range(2, len(trades) + 2):
            cell = ws.cell(row=row, column=i)
            if c in ("成交金额", "手续费", "资金变动"):
                cell.number_format = "#,##0.00"
            elif c == "价格":
                cell.number_format = c == "价格" and "0.000#" or "#,##0.00"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(trades) + 1)
    ws2 = wb.create_sheet("逐轮汇总")
    cols2 = list(summary[0].keys())
    ws2.append(cols2)
    for c in range(1, len(cols2) + 1):
        ws2.cell(row=1, column=c).font = head
        ws2.cell(row=1, column=c).fill = fill
    for s in summary:
        ws2.append([s[c] for c in cols2])
    for i, c in enumerate(cols2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = 13
        for row in range(2, len(summary) + 2):
            cell = ws2.cell(row=row, column=i)
            if c in ("权利金", "平仓成本", "手续费", "盈亏", "开仓资金", "平仓后资金", "保证金"):
                cell.number_format = "#,##0.00"
            elif c == "收益率":
                cell.number_format = "0.00%"
    ws2.freeze_panes = "A2"
    ws3 = wb.create_sheet("说明")
    rows = [
        ["策略", "dd80 + 备兑：PB<60% 卖认沽价差；PB≥60% 改为买 510050 + 卖 ATM 认购"],
        ["备兑规模", "n = ⌊50% × 资金 ÷ (ETF 价格 × 10,000)⌋ 组；1 组 = 10,000 份 ETF + 1 张认购"],
        ["认沽规模", "组数 = min(⌊50% × 资金 ÷ 1,000⌋, 1200)，保证金 1,000 元/组"],
        ["节奏", "每月到期日收盘开仓，到期前第 6 个交易日收盘平仓"],
        ["费用", "期权 2.5 元/张/边；ETF 佣金万分之一，无印花税"],
        ["分红", "ETF 持有期间跨过分红除权日的，按每份分红计入现金"],
        ["初始资金", "300,000 元"],
        ["期末资金", round(cap, 2)],
        ["成交笔数", len(trades)],
        ["轮数", len(summary)],
        ["净盈亏", round(sum(s["盈亏"] for s in summary), 2)],
        ["生成时间", dt.datetime.now().strftime("%Y-%m-%d %H:%M")],
    ]
    for r in rows:
        ws3.append(r)
    ws3.column_dimensions["A"].width = 14
    ws3.column_dimensions["B"].width = 70
    for row in ws3.iter_rows():
        row[0].font = head
    wb.save(os.path.join(OUT, "covered_statement.xlsx"))
    print("wrote xlsx/csv")


if __name__ == "__main__":
    main()
