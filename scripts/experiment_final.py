# -*- coding: utf-8 -*-
"""Final candidate check: yearly profile, fees, and a couple of neighbours."""
import json

import backtest as bt

FULL = ("2015-03-02", "2026-11-27")
CFG = [
    ("基线 (到期平仓, ATM/0.1)", dict(rule="to-expiry")),
    ("到期前6天平仓", dict(rule="to-expiry", exit_before=6)),
    ("前6天+权利金>=30%", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30)),
    ("前6天+权利金>=30%+宽度0.05", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30, width=0.05)),
    ("前6天+宽度0.05", dict(rule="to-expiry", exit_before=6, width=0.05)),
    ("前6天+权利金>=30%+费2", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=2)),
    ("前6天+权利金>=30%+费5", dict(rule="to-expiry", exit_before=6, min_credit_ratio=0.30, fee=5)),
]
out = []
for name, kw in CFG:
    b = bt.Backtest(FULL[0], FULL[1], **kw)
    r, d = b.run()
    s = bt.summarize(r, d, dict(kw, start=FULL[0], end=FULL[1]))
    s["_name"] = name
    s["_calmar"] = round(s["total_pnl"] / s["max_drawdown"], 2)
    out.append({"name": name, "kw": kw, "summary": s,
                "yearly": {y: v["pnl"] for y, v in s["yearly"].items()}})
    print("%-30s n=%3d pnl=%7.0f win=%5.1f%% plr=%.2f pf=%.2f dd=%6.0f calmar=%.2f fee=%.0f"
          % (name, s["rounds"], s["total_pnl"], s["win_rate"] * 100, s["profit_loss_ratio"],
             s["profit_factor"], s["max_drawdown"], s["_calmar"], s["total_fee"]))

print()
print("逐年对比:")
years = sorted(set().union(*[set(o["yearly"]) for o in out]))
print("year  " + "  ".join("%-12s" % o["name"][:12] for o in out))
for y in years:
    print(y + "  " + "  ".join("%-12.0f" % o["yearly"].get(y, 0) for o in out))

json.dump(out, open("../output/experiment_final.json", "w"), ensure_ascii=False, indent=1)
