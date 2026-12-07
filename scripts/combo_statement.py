# -*- coding: utf-8 -*-
"""组合方案(35% 保证金 + 30% 冷却) 交割单 + 报告数据."""
import csv
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")


def main():
    d = json.load(open(os.path.join(OUT, "combo.json"), encoding="utf-8"))["combo"]
    tr = d["trades"]
    rows = []
    for i, t in enumerate(tr, 1):
        rows.append({"序号": i, "开仓日": t["开仓日"], "平仓日": t["平仓日"], "到期月": t["到期月"],
                     "行权价": t["行权价"], "低腿行权价": t["低腿"], "组数": t["组数"],
                     "权利金/宽度": t["权利金/宽度"], "标的开仓": t["标的开仓"], "标的平仓": t["标的平仓"],
                     "单组盈亏": t["单组盈亏"], "盈亏(元)": t["盈亏"], "开仓资金": t["开仓资金"],
                     "卖腿代码": t["卖腿代码"], "买腿代码": t["买腿代码"],
                     "卖腿名称": t["卖腿名称"], "买腿名称": t["买腿名称"]})
    with open(os.path.join(OUT, "combo_statement.csv"), "w", newline="", encoding="utf-8-sig") as f:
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
        ws.column_dimensions[get_column_letter(i)].width = 24 if "名称" in c or "代码" in c else 12
        for row in range(2, len(rows) + 2):
            cell = ws.cell(row=row, column=i)
            if c in ("盈亏(元)", "开仓资金", "单组盈亏"):
                cell.number_format = "#,##0.00"
            elif c == "权利金/宽度":
                cell.number_format = "0.0%"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(rows) + 1)

    ws2 = wb.create_sheet("逐轮汇总")
    cols2 = ["序号", "开仓日", "平仓日", "到期月", "行权价", "组数", "权利金/宽度",
             "标的开仓", "标的平仓", "单组盈亏", "盈亏", "开仓资金", "平仓后资金"]
    ws2.append(cols2)
    for c in range(1, len(cols2) + 1):
        ws2.cell(row=1, column=c).font = head
        ws2.cell(row=1, column=c).fill = fill
    for i, r in enumerate(d["detail"], 1):
        ws2.append([i, r["entry"], r["exit"], r["expiry"], r["k1"], r["lots"], r["ratio"],
                    r["S_in"], r["S_out"], r["per"], r["pnl"], r["cap_before"], r["cap_after"]])
    for i, c in enumerate(cols2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = 13
        for row in range(2, len(d["detail"]) + 2):
            cell = ws2.cell(row=row, column=i)
            if c in ("盈亏", "开仓资金", "平仓后资金", "单组盈亏"):
                cell.number_format = "#,##0.00"
            elif c == "权利金/宽度":
                cell.number_format = "0.0%"
    ws2.freeze_panes = "A2"

    ws3 = wb.create_sheet("刹车记录")
    ws3.append(["触发日", "权益回撤", "当时资金", "处理"])
    for c in range(1, 5):
        ws3.cell(row=1, column=c).font = head
        ws3.cell(row=1, column=c).fill = fill
    for b in d["brakes"]:
        ws3.append([b["date"], b["dd"], round(b["cap"], 2), "空仓到下个到期日"])
    for row in range(2, len(d["brakes"]) + 2):
        ws3.cell(row=row, column=2).number_format = "0.0%"
        ws3.cell(row=row, column=3).number_format = "#,##0.00"
    ws3.column_dimensions["A"].width = 14
    ws3.column_dimensions["B"].width = 12
    ws3.column_dimensions["C"].width = 14
    ws3.column_dimensions["D"].width = 20

    ws4 = wb.create_sheet("说明")
    for r in [["策略", "plan_pb60 连续持仓 + 30% 回撤冷却 + 35% 保证金"],
              ["闸门", "PB 5 年分位 < 60% 且 权利金/宽度 ≥ 30%"],
              ["节奏", "平仓当日立即开下一月合约"],
              ["冷却", "权益从峰值回撤 > 30% 时空仓到下个到期日"],
              ["仓位", "组数 = ⌊35% × 资金 ÷ 1,000⌋"],
              ["手续费", "2.5 元/张/边"],
              ["初始资金", 300000],
              ["期末资金", round(d["final"], 2)],
              ["轮数", len(rows)],
              ["刹车触发", len(d["brakes"])],
              ["生成时间", dt.datetime.now().strftime("%Y-%m-%d %H:%M")]]:
        ws4.append(r)
    ws4.column_dimensions["A"].width = 14
    ws4.column_dimensions["B"].width = 70
    for row in ws4.iter_rows():
        row[0].font = head
    wb.save(os.path.join(OUT, "combo_statement.xlsx"))
    print("trades", len(rows), "final", round(d["final"]), "brakes", len(d["brakes"]))


if __name__ == "__main__":
    main()
