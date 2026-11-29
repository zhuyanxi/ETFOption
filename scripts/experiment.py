# -*- coding: utf-8 -*-
"""Run a grid of bull-put-spread variants and rank them.

All variants share the base rules: enter on an expiry day, sell the put whose
strike is closest to (spot - offset), buy the put 'width' lower, hold N trading
days / to expiry.  Optional filters skip a month without opening a position.
"""
import json
import os

import backtest as bt

START, END = "2015-03-02", "2026-11-27"
CONFIGS = []


def add(name, **kw):
    base = dict(rule="to-expiry")
    base.update(kw)
    CONFIGS.append((name, base))


add("基线: 到期平仓, ATM/0.1")

for off in (0.05, 0.10, 0.15):
    add("短腿下移 %.2f" % off, strike_offset=off)

for w in (0.05, 0.15, 0.20):
    add("宽度 %.2f" % w, width=w)

for n in (1, 3, 5):
    add("到期前 %d 天平仓" % n, exit_before=n)

for n in (60, 120, 200):
    add("MA%d 趋势过滤" % n, trend_ma=n)

for r in (0.25, 0.30, 0.35):
    add("权利金/宽度 >= %.0f%%" % (r * 100), min_credit_ratio=r)

add("OTM0.05 + MA200", strike_offset=0.05, trend_ma=200)
add("OTM0.10 + MA200", strike_offset=0.10, trend_ma=200)
add("MA200 + 提前3天", trend_ma=200, exit_before=3)
add("OTM0.05 + MA200 + 提前3天", strike_offset=0.05, trend_ma=200, exit_before=3)
add("MA200 + 权利金>=30%", trend_ma=200, min_credit_ratio=0.30)
add("OTM0.05 + MA200 + 权利金>=30%", strike_offset=0.05, trend_ma=200, min_credit_ratio=0.30)
add("宽度0.15 + MA200", width=0.15, trend_ma=200)

# 7) 三个"经济上说得通"的改进: 窄价差 / 权利金过滤 / 到期前平仓
for eb in (2, 4, 5, 6, 8):
    add("到期前 %d 天平仓" % eb, exit_before=eb)
add("宽度0.05 + 提前5天", width=0.05, exit_before=5)
add("宽度0.05 + 权利金>=30%", width=0.05, min_credit_ratio=0.30)
add("权利金>=30% + 提前5天", min_credit_ratio=0.30, exit_before=5)
add("宽度0.05 + 权利金>=30% + 提前5天", width=0.05, min_credit_ratio=0.30, exit_before=5)
add("宽度0.05 + 权利金>=35% + 提前5天", width=0.05, min_credit_ratio=0.35, exit_before=5)
add("宽度0.05 + 权利金>=25% + 提前5天", width=0.05, min_credit_ratio=0.25, exit_before=5)


def run():
    out = []
    for name, kw in CONFIGS:
        b = bt.Backtest(START, END, **kw)
        rounds, daily = b.run()
        s = bt.summarize(rounds, daily, dict(kw, start=START, end=END))
        s["_name"] = name
        s["_kw"] = kw
        s["_trades"] = len(rounds) * (2 if kw.get("rule") == "to-expiry" and not kw.get("exit_before") else 4)
        s["_avg_risk"] = round(sum(r["risk_yuan"] for r in rounds) / max(1, len(rounds)), 1)
        s["_calmar"] = round(s["total_pnl"] / s["max_drawdown"], 3) if s["max_drawdown"] else None
        s["_pnl_per_risk"] = round(s["total_pnl"] / (s["_avg_risk"] * max(1, len(rounds))) * 100, 2)
        out.append(s)
        print("%-34s n=%3d pnl=%8.0f win=%5.1f%% plr=%.2f dd=%7.0f calmar=%.2f pnl/risk=%.1f%%" % (
            name, s["rounds"], s["total_pnl"], s["win_rate"] * 100,
            s["profit_loss_ratio"], s["max_drawdown"], s["_calmar"], s["_pnl_per_risk"]))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "experiment_grid.json"), "w"),
              ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    run()
