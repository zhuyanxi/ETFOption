# -*- coding: utf-8 -*-
"""混合策略: 生成交割单(xlsx/csv) + 报告数据."""
import csv
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
SRC = sys.argv[1] if len(sys.argv) > 1 else "hybrid_加仓0.5_1_1.5pct.json"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "hybrid"


def main():
    d = json.load(open(os.path.join(OUT, SRC), encoding="utf-8"))
    trades = d["trades"]
    rows = []
    for i, t in enumerate(trades, 1):
        rows.append({
            "序号": i, "开仓日": t["开仓日"], "平仓日": t["平仓日"], "模式": t["模式"],
            "卖腿代码": t["卖腿代码"], "卖腿名称": t["卖腿名称"],
            "买腿代码": t["买腿代码"], "买腿名称": t["买腿名称"],
            "行权价": t["行权价"], "低腿行权价": t["低腿"], "组数": t["组数"],
            "权利金": t["权利金"], "平仓成本": t["平仓成本"], "手续费": t["手续费"],
            "盈亏": t["盈亏"],
            "开仓资金": round(sum(r["盈亏"] for r in rows) + 300000.0, 2),
        })
    # 逐轮汇总
    summ = []
    for i, r in enumerate(d["rounds"], 1):
        summ.append({"序号": i, "开仓日": r["entry"], "平仓日": r["exit"], "模式": r["mode"],
                     "档数": r["tranches"], "组数": r["lots"], "盈亏": r["pnl"],
                     "平仓后资金": r["cap"]})

    with open(os.path.join(OUT, PREFIX + "_statement.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    with open(os.path.join(OUT, PREFIX + "_rounds.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0].keys()))
        w.writeheader(); w.writerows(summ)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    fill = PatternFill("solid", fgColor="F3EFE6"); head = Font(bold=True)
    ws = wb.active; ws.title = "成交明细"
    cols = list(rows[0].keys())
    ws.append(cols)
    for c in range(1, len(cols) + 1):
        ws.cell(row=1, column=c).font = head
        ws.cell(row=1, column=c).fill = fill
        ws.cell(row=1, column=c).alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r[c] for c in cols])
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = 22 if "名称" in c or "代码" in c else 11
        for row in range(2, len(rows) + 2):
            cell = ws.cell(row=row, column=i)
            if c in ("权利金", "平仓成本", "手续费", "盈亏", "开仓资金"):
                cell.number_format = "#,##0.00"
    ws.freeze_panes = "A2"; ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(rows) + 1)

    ws2 = wb.create_sheet("逐轮汇总")
    cols2 = list(summ[0].keys())
    ws2.append(cols2)
    for c in range(1, len(cols2) + 1):
        ws2.cell(row=1, column=c).font = head
        ws2.cell(row=1, column=c).fill = fill
    for r in summ:
        ws2.append([r[c] for c in cols2])
    for i, c in enumerate(cols2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = 13
        for row in range(2, len(summ) + 2):
            cell = ws2.cell(row=row, column=i)
            if c in ("盈亏", "平仓后资金"):
                cell.number_format = "#,##0.00"
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("说明")
    is_pb = "PB" in SRC
    for r in [["策略", "混合：PB<1.1 深价值档 + 其余用分位 60% 闸门"],
              ["深价值触发", "开仓日 PB 绝对值 < 1.1"],
              ["加仓规则", ("PB 台阶：<1.10→50%、<1.05→60%、<1.00→70%、<0.95→80%，持有期内按日频估算 PB 触发" if is_pb
                          else "价格台阶：持有期内收盘价相对开仓价跌 0.5%→60%、1%→70%、1.5%→80%")],
              ["分位档", "PB≥1.1 时，分位 < 60% 开 50% 仓位，否则空仓"],
              ["每轮结构", "卖出 ATM 认沽 + 买入低 0.1 元认沽；到期前第 6 个交易日平仓"],
              ["手续费", "2.5 元/张/边"],
              ["初始资金", 300000],
              ["期末资金", round(d["final"], 2)],
              ["成交笔数", len(rows)],
              ["轮数", len(summ)],
              ["净盈亏", round(sum(x["盈亏"] for x in rows), 2)],
              ["生成时间", dt.datetime.now().strftime("%Y-%m-%d %H:%M")]]:
        ws3.append(r)
    ws3.column_dimensions["A"].width = 14
    ws3.column_dimensions["B"].width = 76
    for row in ws3.iter_rows():
        row[0].font = head
    wb.save(os.path.join(OUT, PREFIX + "_statement.xlsx"))
    print("trades", len(rows), "rounds", len(summ), "final", round(d["final"]))


if __name__ == "__main__":
    main()
