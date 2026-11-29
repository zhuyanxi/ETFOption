# -*- coding: utf-8 -*-
"""dd80 策略（PB<60% + 50% 保证金 + 1200 手）的逐笔交割单.

输出: output/dd80_statement.csv / .xlsx / .html
"""
import csv
import datetime as dt
import json
import os

import backtest as bt
import high_dd_report as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
INITIAL, MARGIN, FEE, FRAC, MAX_LOTS = 300000.0, 1000.0, 2.5, 0.5, 1200


def build():
    pb = H.pb_fn()
    gate = lambda d: (pb(d) if pb(d) is not None else 0.5) < 0.6
    b = bt.Backtest(H.START, H.END, rule="to-expiry", exit_before=6,
                    min_credit_ratio=0.30, fee=FEE, gate=gate)
    rounds, _ = b.run()

    con = __import__("sqlite3").connect(H.DB)
    con.row_factory = __import__("sqlite3").Row
    names = {}
    for r in con.execute("SELECT security_id, symbol, symbol_initial, contract_id, contract_id_initial, is_adjusted, adjust_date FROM option_contract"):
        names[r["security_id"]] = dict(r)
    con.close()

    cap = INITIAL
    trades, summary = [], []
    seq = 0
    for k, r in enumerate(rounds, 1):
        lots = min(int(FRAC * cap // MARGIN), MAX_LOTS)
        if lots < 1:
            continue
        entry, exit_ = r["entry_date"], r["exit_date"]
        s_id, l_id = r["short_id"], r["long_id"]
        sn, ln = names[s_id], names[l_id]

        def nm(c, d):
            init = c["is_adjusted"] and c["adjust_date"] and d < c["adjust_date"]
            return (c["symbol_initial"] if init else c["symbol"],
                    c["contract_id_initial"] if init else c["contract_id"])

        s_name, s_code = nm(sn, entry)
        l_name, l_code = nm(ln, entry)
        s_name_x, s_code_x = nm(sn, exit_)
        l_name_x, l_code_x = nm(ln, exit_)

        leg_rows = [
            (entry, "卖出", "开仓", s_code, s_name, r["entry_short"], r["unit_short_in"]),
            (entry, "买入", "开仓", l_code, l_name, r["entry_long"], r["unit_long_in"]),
            (exit_, "买入", "平仓", s_code_x, s_name_x, r["exit_short"], r["unit_short_out"]),
            (exit_, "卖出", "平仓", l_code_x, l_name_x, r["exit_long"], r["unit_long_out"]),
        ]
        credit = cost = 0.0
        for (d, side, oc, code, name, px, unit) in leg_rows:
            seq += 1
            amt = round(px * unit * lots, 2)
            fee = round(FEE * lots, 2)
            cash = (amt if side == "卖出" else -amt) - fee
            if oc == "开仓":
                credit += amt if side == "卖出" else -amt
            else:
                cost += amt if side == "买入" else -amt
            trades.append({
                "序号": seq, "成交日": d, "合约代码": code, "合约名称": name,
                "买卖": side, "开平": oc, "价格": round(px, 4), "数量": lots,
                "合约单位": int(unit), "成交金额": amt, "手续费": fee,
                "资金变动": round(cash, 2), "轮次": k,
            })
        pnl = round(lots * r["pnl_yuan"], 2)
        summary.append({
            "轮次": k, "开仓日": entry, "平仓日": exit_, "行权价": round(r["atm_strike"], 3),
            "低腿行权价": round(r["long_strike"], 3), "组数": lots,
            "保证金": lots * MARGIN, "权利金收入": round(credit, 2),
            "平仓成本": round(cost, 2), "手续费": round(4 * FEE * lots, 2),
            "盈亏": pnl, "开仓资金": round(cap, 2), "平仓后资金": round(cap + pnl, 2),
            "收益率": round(pnl / cap, 6) if cap else 0, "标的开盘": r["underlying"],
        })
        cap += pnl
    return trades, summary, cap


def write_csv(trades, summary):
    path = os.path.join(OUT, "dd80_statement.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0].keys()))
        w.writeheader()
        w.writerows(trades)
    p2 = os.path.join(OUT, "dd80_rounds.csv")
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    return path, p2


def write_xlsx(trades, summary, final):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    fill = PatternFill("solid", fgColor="F3EFE6")
    head = Font(bold=True)

    ws = wb.active
    ws.title = "成交明细"
    cols = list(trades[0].keys())
    ws.append(cols)
    for c in range(1, len(cols) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = head
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")
    for t in trades:
        ws.append([t[c] for c in cols])
    widths = {"合约代码": 22, "合约名称": 20, "成交日": 11, "序号": 6, "轮次": 6,
              "价格": 9, "数量": 7, "合约单位": 9, "成交金额": 12, "手续费": 9, "资金变动": 12}
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(c, 8)
        for row in range(2, len(trades) + 2):
            cell = ws.cell(row=row, column=i)
            if c in ("成交金额", "手续费", "资金变动"):
                cell.number_format = "#,##0.00"
            elif c == "价格":
                cell.number_format = "0.0000"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(trades) + 1)

    ws2 = wb.create_sheet("逐轮汇总")
    cols2 = list(summary[0].keys())
    ws2.append(cols2)
    for c in range(1, len(cols2) + 1):
        cell = ws2.cell(row=1, column=c)
        cell.font = head
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")
    for s in summary:
        ws2.append([s[c] for c in cols2])
    for i, c in enumerate(cols2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = 12 if c not in ("开仓日", "平仓日") else 11
        for row in range(2, len(summary) + 2):
            cell = ws2.cell(row=row, column=i)
            if c in ("权利金收入", "平仓成本", "手续费", "盈亏", "开仓资金", "平仓后资金", "保证金"):
                cell.number_format = "#,##0.00"
            elif c == "收益率":
                cell.number_format = "0.00%"
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("说明")
    rows = [
        ["策略", "V2+ 认沽牛市价差 + PB<60% 估值闸门"],
        ["组合", "卖出 ATM 认沽 1 张 + 买入低 0.1 元认沽 1 张（1 组 = 2 张）"],
        ["节奏", "每月到期日收盘开仓，到期前第 6 个交易日收盘平仓"],
        ["仓位", "组数 = min(⌊50% × 开仓资金 ÷ 1,000⌋, 1200)，保证金 1,000 元/组"],
        ["手续费", "2.5 元/张/边；1 组 4 笔 = 10 元/轮"],
        ["定价", "全部按当日收盘价成交，未计滑点"],
        ["初始资金", "300,000 元"],
        ["期末资金", round(final, 2)],
        ["成交笔数", len(trades)],
        ["轮数", len(summary)],
        ["权利金合计", round(sum(s["权利金收入"] for s in summary), 2)],
        ["平仓成本合计", round(sum(s["平仓成本"] for s in summary), 2)],
        ["手续费合计", round(sum(s["手续费"] for s in summary), 2)],
        ["净盈亏", round(sum(s["盈亏"] for s in summary), 2)],
        ["数据截止", "2026-11-27；最后一轮（2026-11-25 开仓）为截断平仓，非完整周期"],
        ["费用口径", "手续费 2.5 元/张/边；未计滑点与交易所规费"],
        ["生成时间", dt.datetime.now().strftime("%Y-%m-%d %H:%M")],
    ]
    for r in rows:
        ws3.append(r)
    ws3.column_dimensions["A"].width = 16
    ws3.column_dimensions["B"].width = 60
    for row in ws3.iter_rows():
        row[0].font = head

    path = os.path.join(OUT, "dd80_statement.xlsx")
    wb.save(path)
    return path


def main():
    trades, summary, final = build()
    c1, c2 = write_csv(trades, summary)
    x = write_xlsx(trades, summary, final)
    payload = {"trades": trades, "summary": summary, "final": round(final, 2),
               "total_credit": round(sum(s["权利金收入"] for s in summary), 2),
               "total_cost": round(sum(s["平仓成本"] for s in summary), 2),
               "total_fee": round(sum(s["手续费"] for s in summary), 2),
               "pnl": round(sum(s["盈亏"] for s in summary), 2)}
    json.dump(payload, open(os.path.join(OUT, "dd80_statement.json"), "w"), ensure_ascii=False, indent=1)
    print("trades", len(trades), "rounds", len(summary), "final", round(final))
    print("credit", payload["total_credit"], "cost", payload["total_cost"],
          "fee", payload["total_fee"], "pnl", payload["pnl"])
    print(c1, c2, x)


if __name__ == "__main__":
    main()
