# -*- coding: utf-8 -*-
"""PB / PE 阈值稳健性扫描."""
import json
import os

import backtest as bt
from optimize_final import run, pct_or
from optimize_v2p import END, START, make_pct, load_series

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

pe, iv = load_series()
pe_pct = make_pct(pe, 1, 60, 24)
pb_pct = make_pct(pe, 2, 60, 24)

res = {}
print("PB 阈值扫描:")
for th in (0.3, 0.4, 0.5, 0.6, 0.7):
    gate = lambda d, th=th: pct_or(pb_pct(d)) < th
    full, _ = run(gate)
    oos, _ = run(gate, start="2022-01-01")
    res["pb%.1f" % th] = {"full": full, "oos": oos}
    print("  PB<%d%%: 轮数%3d 年化%6.1f%% 回撤%5.1f%% 期末%9.0f | OOS 轮数%2d 年化%6.1f%% 回撤%5.1f%%"
          % (th * 100, full["rounds"], full["cagr"] * 100, full["ddp"] * 100, full["final"],
             oos["rounds"], oos["cagr"] * 100, oos["ddp"] * 100))
print()
print("PE 阈值扫描 (同口径):")
for th in (0.3, 0.4, 0.5, 0.6, 0.7):
    gate = lambda d, th=th: pct_or(pe_pct(d)) < th
    full, _ = run(gate)
    oos, _ = run(gate, start="2022-01-01")
    res["pe%.1f" % th] = {"full": full, "oos": oos}
    print("  PE<%d%%: 轮数%3d 年化%6.1f%% 回撤%5.1f%% 期末%9.0f | OOS 轮数%2d 年化%6.1f%% 回撤%5.1f%%"
          % (th * 100, full["rounds"], full["cagr"] * 100, full["ddp"] * 100, full["final"],
             oos["rounds"], oos["cagr"] * 100, oos["ddp"] * 100))
json.dump(res, open(os.path.join(OUT, "v2p_sweep.json"), "w"), ensure_ascii=False, indent=1)
