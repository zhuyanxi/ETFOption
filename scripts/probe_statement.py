# -*- coding: utf-8 -*-
"""探测方案交割单."""
import csv
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
SRC = sys.argv[1] if len(sys.argv) > 1 else "probe_70_40.json"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "probe"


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
            "权利金(元/组)": t["权利金(元/组)"], "权利金/宽度": t["权利金/宽度"],
            "平仓成本(元/组)": t["平仓成本(元/组)"], "手续费(元/组)": t["手续费(元/组)"],
            "盈亏(元)": t["盈亏(元)"], "开仓资金": t["开仓资金"],
        })
    with open(os.path.join(OUT, PREFIX + "_statement.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook(); fill = PatternFill("solid", fgColor="F3EFE6"); head = Font(bold=True)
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
            if c in ("权利金(元/组)", "平仓成本(元/组)", "手续费(元/组)", "盈亏(元)", "开仓资金"):
                cell.number_format = "#,##0.00"
            elif c == "权利金/宽度":
                cell.number_format = "0.0%"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(rows) + 1)

    ws2 = wb.create_sheet("逐轮汇总")
    cols2 = ["序号", "开仓日", "平仓日", "模式", "组数", "权利金/宽度", "盈亏", "平仓后资金"]
    ws2.append(cols2)
    for c in range(1, len(cols2) + 1):
        ws2.cell(row=1, column=c).font = head
        ws2.cell(row=1, column=c).fill = fill
    for i, r in enumerate(d["detail"], 1):
        ws2.append([i, r["entry"], r["exit"], r["mode"], r["lots"], r["ratio"], r["pnl"], r["cap"]])
    for i, c in enumerate(cols2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = 14
        for row in range(2, len(d["detail"]) + 2):
            cell = ws2.cell(row=row, column=i)
            if c in ("盈亏", "平仓后资金"):
                cell.number_format = "#,##0.00"
            elif c == "权利金/宽度":
                cell.number_format = "0.0%"
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("说明")
    for r in [["策略", "plan_pb60 + 空窗期逐日探测"],
              ["正常开仓", "周期起点同时满足：PB 5 年分位 < 60% 且 权利金/宽度 ≥ 30%"],
              ["探测开仓", "不满足时逐日检查：PB 分位 < 70% 且 权利金/宽度 ≥ 40%"],
              ["平仓", "合约到期前第 6 个交易日收盘"],
              ["仓位", "组数 = ⌊50% × 资金 ÷ 1,000⌋"],
              ["手续费", "2.5 元/张/边"],
              ["初始资金", 300000],
              ["期末资金", round(d["final"], 2)],
              ["轮数", len(d["detail"])],
              ["其中探测", d["probe_n"]],
              ["探测部分盈亏", d["probe_pnl"]],
              ["生成时间", dt.datetime.now().strftime("%Y-%m-%d %H:%M")]]:
        ws3.append(r)
    ws3.column_dimensions["A"].width = 16
    ws3.column_dimensions["B"].width = 70
    for row in ws3.iter_rows():
        row[0].font = head
    wb.save(os.path.join(OUT, PREFIX + "_statement.xlsx"))
    print("trades", len(rows), "final", round(d["final"]))


if __name__ == "__main__":
    main()
