# -*- coding: utf-8 -*-
"""Fine grid + out-of-sample split around the two promising levers."""
import json
import os

import backtest as bt

FULL = ("2015-03-02", "2026-11-27")
IS = ("2015-03-02", "2021-12-31")
OOS = ("2022-01-04", "2026-11-27")

CFG = [("基线", dict(rule="to-expiry"))]
for eb in (3, 4, 5, 6, 7):
    CFG.append(("到期前%d天" % eb, dict(rule="to-expiry", exit_before=eb)))
for c in (0.25, 0.30, 0.35):
    CFG.append(("权利金>=%d%%" % int(c * 100), dict(rule="to-expiry", min_credit_ratio=c)))
for eb in (5, 6):
    for c in (0.25, 0.30):
        CFG.append(("前%d天+权利金>=%d%%" % (eb, int(c * 100)),
                    dict(rule="to-expiry", exit_before=eb, min_credit_ratio=c)))


def run_cfg(kw, span):
    b = bt.Backtest(span[0], span[1], **kw)
    r, d = b.run()
    s = bt.summarize(r, d, dict(kw, start=span[0], end=span[1]))
    s["_calmar"] = round(s["total_pnl"] / s["max_drawdown"], 2) if s["max_drawdown"] else None
    s["_avg_risk"] = round(sum(x["risk_yuan"] for x in r) / max(1, len(r)), 1)
    return s


rows = []
for name, kw in CFG:
    f = run_cfg(kw, FULL)
    i = run_cfg(kw, IS)
    o = run_cfg(kw, OOS)
    rows.append({"name": name, "kw": kw,
                 "full": {k: f[k] for k in ("rounds", "total_pnl", "win_rate", "profit_loss_ratio",
                                            "max_drawdown", "avg_return_on_risk")} | {"calmar": f["_calmar"]},
                 "is": {k: i[k] for k in ("rounds", "total_pnl", "win_rate", "max_drawdown")} | {"calmar": i["_calmar"]},
                 "oos": {k: o[k] for k in ("rounds", "total_pnl", "win_rate", "max_drawdown")} | {"calmar": o["_calmar"]}})
    print("%-18s FULL n=%3d pnl=%7.0f dd=%6.0f calmar=%.2f | IS pnl=%7.0f calmar=%.2f | OOS pnl=%7.0f calmar=%.2f"
          % (name, f["rounds"], f["total_pnl"], f["max_drawdown"], f["_calmar"],
             i["total_pnl"], i["_calmar"], o["total_pnl"], o["_calmar"]))

json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "experiment_oos.json"), "w"),
          ensure_ascii=False, indent=1)
