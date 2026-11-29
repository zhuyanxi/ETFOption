# -*- coding: utf-8 -*-
"""上证50ETF(510050): 每月第四个星期三收盘 -> 下月第四个星期三收盘 的涨跌统计.

规则
----
* 第四个星期三若遇非交易日, 顺延至下一个交易日 (与上交所期权到期日规则一致);
* 涨跌额 = 下月收盘 - 本月收盘; 涨跌幅 = 涨跌额 / 本月收盘;
* 区间末若下月第四个星期三尚无数据, 该轮不计入.
"""
import csv
import datetime as dt
import json
import os
import sqlite3
from statistics import mean, median, pstdev

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")


def fourth_wednesday(year, month):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(2 - d.weekday()) % 7)
    return d + dt.timedelta(days=21)


def main():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = {r["trade_date"]: r["close"] for r in
            con.execute("SELECT trade_date, close FROM etf_daily ORDER BY trade_date")}
    cal = sorted(rows)
    cal_set = set(cal)
    con.close()

    def roll_to_trading(d):
        cur = d
        for _ in range(12):
            if cur.isoformat() in cal_set:
                return cur
            cur += dt.timedelta(days=1)
        return None

    # 每个月的第四个星期三 (顺延后)
    anchors = []
    y, m = 2005, 2
    while (y, m) <= (2026, 12):
        d = roll_to_trading(fourth_wednesday(y, m))
        if d and d.isoformat() in rows:
            anchors.append((y, m, d.isoformat(), rows[d.isoformat()]))
        m += 1
        if m > 12:
            m = 1
            y += 1

    cycles = []
    for (y1, m1, d1, c1), (y2, m2, d2, c2) in zip(anchors, anchors[1:]):
        diff = c2 - c1
        pct = diff / c1
        cycles.append({
            "month": f"{y1:04d}-{m1:02d}",
            "start_date": d1, "end_date": d2,
            "start_close": round(c1, 4), "end_close": round(c2, 4),
            "change": round(diff, 4), "pct": round(pct, 6),
            "abs_change": round(abs(diff), 4), "abs_pct": round(abs(pct), 6),
            "direction": "涨" if diff > 0 else ("跌" if diff < 0 else "平"),
        })

    # ---------------- 统计 ----------------
    def stats(rows_, label):
        if not rows_:
            return {}
        ch = [r["change"] for r in rows_]
        ab = [r["abs_change"] for r in rows_]
        pc = [r["pct"] for r in rows_]
        abp = [r["abs_pct"] for r in rows_]
        up = sum(1 for r in rows_ if r["change"] > 0)
        down = sum(1 for r in rows_ if r["change"] < 0)
        flat = len(rows_) - up - down

        def q(v, p):
            v = sorted(v)
            i = min(len(v) - 1, max(0, int(round(p * (len(v) - 1)))))
            return v[i]

        return {
            "label": label, "n": len(rows_),
            "up": up, "down": down, "flat": flat,
            "up_ratio": round(up / len(rows_), 4),
            "abs_mean": round(mean(ab), 4), "abs_median": round(median(ab), 4),
            "abs_std": round(pstdev(ab), 4),
            "abs_min": round(min(ab), 4), "abs_max": round(max(ab), 4),
            "abs_p25": round(q(ab, 0.25), 4), "abs_p75": round(q(ab, 0.75), 4),
            "abs_p90": round(q(ab, 0.90), 4),
            "pct_mean": round(mean(abp), 6), "pct_median": round(median(abp), 6),
            "pct_std": round(pstdev(abp), 6),
            "pct_max": round(max(abp), 6), "pct_p90": round(q(abp, 0.90), 6),
            "signed_mean": round(mean(ch), 4),
            "max_up": round(max(ch), 4), "max_down": round(min(ch), 4),
            "over_0_1": sum(1 for r in rows_ if r["abs_change"] > 0.1),
            "down_over_0_1": sum(1 for r in rows_ if r["change"] < -0.1),
        }

    all_stats = stats(cycles, "全区间 2005-02 ~ 2026-11")
    opt_stats = stats([c for c in cycles if c["start_date"] >= "2015-02-09"], "期权时代 2015-02 ~ 2026-11")

    out = {
        "cycles": cycles,
        "stats": {"all": all_stats, "options_era": opt_stats},
        "meta": {
            "first_cycle": cycles[0]["start_date"] if cycles else None,
            "last_cycle": cycles[-1]["start_date"] if cycles else None,
            "n": len(cycles),
        },
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "monthly_wednesday_move.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "monthly_wednesday_move.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(cycles[0].keys()))
        wr.writeheader()
        wr.writerows(cycles)

    for s in (all_stats, opt_stats):
        print(f"== {s['label']}: n={s['n']} up={s['up']} down={s['down']} up_ratio={s['up_ratio']*100:.1f}%")
        print(f"   绝对涨跌(元): mean={s['abs_mean']:.4f} median={s['abs_median']:.4f} std={s['abs_std']:.4f} "
              f"p25={s['abs_p25']:.4f} p75={s['abs_p75']:.4f} p90={s['abs_p90']:.4f} max={s['abs_max']:.4f}")
        print(f"   绝对涨跌(%): mean={s['pct_mean']*100:.2f}% median={s['pct_median']*100:.2f}% "
              f"std={s['pct_std']*100:.2f}% p90={s['pct_p90']*100:.2f}% max={s['pct_max']*100:.2f}%")
        print(f"   上涨最大={s['max_up']:.4f} 下跌最大={s['max_down']:.4f} "
              f"|涨跌|>0.1元: {s['over_0_1']}/{s['n']} ({s['over_0_1']/s['n']*100:.1f}%) "
              f"其中下跌>0.1元: {s['down_over_0_1']} ({s['down_over_0_1']/s['n']*100:.1f}%)")
    print("cycles:", len(cycles), "first:", cycles[0]["start_date"], "last:", cycles[-1]["start_date"])


if __name__ == "__main__":
    main()
