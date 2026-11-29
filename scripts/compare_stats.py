import csv, json, statistics as st
from collections import defaultdict

OUT = "/Volumes/Extend1T/DSH/ETFOption/output"
A = "bt_2015-03-02_2026-11-27_30d_calendar"
B = "bt_exp_2015-03-02_2026-11-27"


def load(tag):
    s = json.load(open(f"{OUT}/{tag}_summary.json"))["summary"]
    r = list(csv.DictReader(open(f"{OUT}/{tag}_rounds.csv", encoding="utf-8")))
    d = {x["trade_date"]: float(x["pnl_yuan"]) for x in csv.DictReader(open(f"{OUT}/{tag}_daily.csv", encoding="utf-8"))}
    return s, r, d


sa, ra, da = load(A)
sb, rb, db = load(B)

def describe(name, s, r, d):
    pnls = [float(x["pnl_yuan"]) for x in r]
    risks = [float(x["risk_yuan"]) for x in r]
    days = [int(x["days"]) for x in r]
    print(f"== {name}")
    print(f"   rounds={s['rounds']} total={s['total_pnl']:,.0f} per_round={s['avg_pnl']:,.1f} "
          f"win={s['win_rate']*100:.1f}% plr={s['profit_loss_ratio']:.2f} pf={s['profit_factor']:.2f}")
    print(f"   dd={s['max_drawdown']:,.0f} best={s['best_round']:,.0f} worst={s['worst_round']:,.0f} "
          f"ror={s['avg_return_on_risk']*100:.1f}%")
    print(f"   avg_risk={st.mean(risks):,.0f} median_risk={st.median(risks):,.0f} avg_days={st.mean(days):.1f} "
          f"std_round={st.pstdev(pnls):,.0f}")
    print(f"   daily: mean={s['daily']['avg']:.2f} std={s['daily']['std']:.2f} "
          f"best={s['daily']['best']:.0f} worst={s['daily']['worst']:.0f} pos={s['daily']['positive_ratio']*100:.1f}%")
    print(f"   streak win={s['max_win_streak']} loss={s['max_loss_streak']} premium={sum(float(x['credit_yuan']) for x in r):,.0f}")
    print(f"   total_risk(sum)={sum(risks):,.0f}  pnl/risk={s['total_pnl']/sum(risks)*100:.1f}%")
    print(f"   trades={'2 legs x round x 2(open+close)' if 'exp' not in name else '2 legs open only'}")

describe("A 30天滚动", sa, ra, da)
describe("B 持有到期", sb, rb, db)

# 年度对照
years = sorted(set(sa["yearly"]) | set(sb["yearly"]))
print("\n== 年度对照")
print(f"{'year':6s}{'A':>10s}{'B':>10s}{'diff':>10s}")
for y in years:
    a = sa["yearly"].get(y, {}).get("pnl", 0)
    b = sb["yearly"].get(y, {}).get("pnl", 0)
    print(f"{y:6s}{a:>10,.0f}{b:>10,.0f}{b-a:>10,.0f}")

# 日盈亏相关性
common = sorted(set(da) & set(db))
xa = [da[d] for d in common]
xb = [db[d] for d in common]
ma, mb = st.mean(xa), st.mean(xb)
cov = sum((x-ma)*(y-mb) for x, y in zip(xa, xb)) / len(common)
corr = cov / (st.pstdev(xa) * st.pstdev(xb))
print(f"\n== 日盈亏相关性: n={len(common)} corr={corr:.3f}")
print(f"   A 年化信噪比(mean/std*sqrt252)={ma/st.pstdev(xa)*(252**0.5):.2f}  "
      f"B={mb/st.pstdev(xb)*(252**0.5):.2f}")
print(f"   A calmar(total/dd)={sa['total_pnl']/sa['max_drawdown']:.2f}  B={sb['total_pnl']/sb['max_drawdown']:.2f}")

# 重叠期
print(f"\n== 区间: {min(common)} .. {max(common)}")

# 亏损轮次分布
for name, r in (("A", ra), ("B", rb)):
    pnls = [float(x['pnl_yuan']) for x in r]
    print(f"   {name}: >0: {sum(1 for p in pnls if p>0)}  =0: {sum(1 for p in pnls if p==0)}  <0: {sum(1 for p in pnls if p<0)}  "
          f"p5={sorted(pnls)[int(len(pnls)*0.05)]:.0f} p95={sorted(pnls)[int(len(pnls)*0.95)]:.0f}")
