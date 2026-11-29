# -*- coding: utf-8 -*-
"""Render a side-by-side comparison of the two strategies."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
A = "bt_2015-03-02_2026-11-27_30d_calendar"
B = "bt_exp_2015-03-02_2026-11-27"

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>两套认沽牛市价差策略对比</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --a:#8a6d3b;--b:#1f6f8b;--up:#c62828;--down:#2e7d32;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --a:#d4b483;--b:#6fc3d9;--up:#ff6b6b;--down:#4ade80;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(22px,3vw,31px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .verdict{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));margin-top:18px}
  .verdict div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .verdict b{display:block;font-size:13px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  .verdict span{font-size:15px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(176px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:6px}
  .kpi-row{display:flex;justify-content:space-between;gap:10px;font-variant-numeric:tabular-nums}
  .kpi-row .a{color:var(--a);font-weight:650;font-size:19px}
  .kpi-row .b{color:var(--b);font-weight:650;font-size:19px}
  .kpi-row .sm{font-size:15px;letter-spacing:-.2px}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:4px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:560px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12.5px;white-space:nowrap;padding:10px 12px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:8px 12px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  .colA{color:var(--a)} .colB{color:var(--b)}
  .win{background:color-mix(in srgb, var(--b) 9%, transparent)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
  .note b{color:var(--ink)}
  @container (width < 620px){
    table,thead,tbody,tr,th,td{display:block}
    thead{display:none}
    caption{display:block;width:100%;padding:10px 12px 6px}
    tbody tr{padding:8px 12px 10px;border-bottom:1px solid var(--line)}
    tbody td,tbody th{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;
      white-space:normal;text-align:right;background:none;position:static}
    tbody td::before,tbody th::before{content:var(--label,"");color:var(--ink-2);font-size:12px}
  }
  footer{margin-top:40px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>两套认沽牛市价差策略 · 对比</h1>
  <p class="sub">同一区间 2015-03-02 ~ 2026-11-27 · 同一选约规则（ATM 卖出 + 低 0.1 元买入，各 1 张）· 收盘价成交 · 未计手续费</p>
</header>

<div class="verdict">
  <div><b>A · 固定持有 30 天</b><span>每轮 30 个自然日到期平仓，到期日须晚于平仓日</span></div>
  <div><b>B · 持有到期</b><span>取最近到期合约，一直拿到到期日按内在价值结算</span></div>
  <div><b>一句话结论</b><span>B 用一半的交易次数赚到 2.5 倍的钱，且对费率不敏感</span></div>
</div>

<h2>核心指标<span class="hint">左 A / 右 B，金额为每张价差</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>累计盈亏<span class="hint">逐日盯市</span></h2>
<figure>
  <div class="legend"><span><i style="background:var(--a)"></i>A · 30 天滚动</span>
                      <span><i style="background:var(--b)"></i>B · 持有到期</span></div>
  <svg id="chart-equity" role="img" aria-label="两套策略累计盈亏曲线对比" viewBox="0 0 960 340"></svg>
  <figcaption id="cap-equity"></figcaption>
</figure>

<h2>年度盈亏<span class="hint">同一标的下，两套策略的亏损年份高度重合</span></h2>
<figure>
  <div class="legend"><span><i style="background:var(--a)"></i>A · 30 天滚动</span>
                      <span><i style="background:var(--b)"></i>B · 持有到期</span></div>
  <svg id="chart-yearly" role="img" aria-label="分年度盈亏对比柱状图" viewBox="0 0 960 320"></svg>
  <figcaption>数据表版本见下方「分年度明细」。</figcaption>
</figure>

<h2>指标对照</h2>
<div class="table-wrapper" role="region" aria-labelledby="cmp-h" tabindex="0">
  <table id="table-compare">
    <caption id="cmp-h">同一区间、同一选约规则下的逐项对比</caption>
    <thead><tr><th scope="col">指标</th><th scope="col" class="colA">A · 30 天滚动</th>
      <th scope="col" class="colB">B · 持有到期</th><th scope="col">差异</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>分年度明细</h2>
<div class="table-wrapper" role="region" aria-labelledby="year-h" tabindex="0">
  <table id="table-yearly">
    <caption id="year-h">逐年盈亏与胜率</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">A 盈亏</th><th scope="col">B 盈亏</th>
      <th scope="col">A 胜率</th><th scope="col">B 胜率</th><th scope="col">差值(B−A)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>手续费敏感性</h2>
<div class="table-wrapper" role="region" aria-labelledby="fee-h" tabindex="0">
  <table id="table-fee">
    <caption id="fee-h">A 每轮 4 笔成交，B 每轮只开仓 2 笔（到期交割无平仓费）</caption>
    <thead><tr><th scope="col">费率(元/张/边)</th><th scope="col">A 总手续费</th><th scope="col">A 净盈亏</th>
      <th scope="col">B 总手续费</th><th scope="col">B 净盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>差异从哪来</h2>
<div class="note">
  <ol>
    <li><b>时间价值的位置。</b>A 在开仓后第 30 天平仓，平均还剩 <b>15 天</b> 到期（中位 14 天）；而认沽价差的权利金衰减主要集中在最后两周——B 把这段吃满了，所以单轮收益高得多（64 元 vs 26 元）。</li>
    <li><b>交易次数减半。</b>A 每轮开平各两条腿（564 笔），B 只在开仓时成交、到期自动行权（284 笔）。按 2 元/张/边，A 的手续费占总权利金 2%，B 只有 0.6%。</li>
    <li><b>结算方式。</b>B 用到期日标的收盘价算内在价值结算，不受"最后成交价"噪声影响；A 必须按当日收盘价平仓，成交价里还带着残余时间价值。</li>
    <li><b>风险形态不同。</b>B 的盈亏比只有 0.59（赢多亏大），靠 70.4% 的胜率取胜，保本胜率 63.0%；A 的盈亏比 0.85，保本胜率 54.1%，但胜率只有 58.9%，安全垫更薄。</li>
    <li><b>不是分散化。</b>两条日盈亏序列相关性 0.77，亏损年份重合（2018/2021/2022/2023 同步亏），叠在一起不会降低回撤——B 只是把同一笔风险敞口放大了。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 明细见 <code>bt_*_rounds.csv</code> / <code>bt_*_daily.csv</code> · 本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=0) => v==null ? "–" : v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = v => v==null ? "–" : (v*100).toFixed(1)+"%";

function el(tag, attrs, parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function niceTicks(min,max,count=5){
  if(min===max){min-=1;max+=1;}
  const span=max-min, step0=span/count, mag=Math.pow(10,Math.floor(Math.log10(step0)));
  const norm=step0/mag;
  const step=(norm<=1?1:norm<=2?2:norm<=2.5?2.5:norm<=5?5:10)*mag;
  const lo=Math.floor(min/step)*step, hi=Math.ceil(max/step)*step, ticks=[];
  for(let v=lo;v<=hi+step*0.5;v+=step)ticks.push(+v.toFixed(10));
  return {lo,hi,ticks,step};
}

function equityChart(svg, series){
  const W=960,H=340,m={l:66,r:18,t:18,b:34};
  svg.innerHTML="";
  const all=series.flatMap(s=>s.points.map(p=>p[1]));
  const labels=series[0].points.map(p=>p[0]);
  const {lo,hi,ticks}=niceTicks(Math.min(0,...all),Math.max(0,...all),5);
  const x=i=>m.l+(i+0.5)/labels.length*(W-m.l-m.r);
  const y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  ticks.forEach(t=>{
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.35:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const stepLbl=Math.max(1,Math.round(labels.length/6));
  labels.forEach((lab,i)=>{
    if(i%stepLbl!==0&&i!==labels.length-1)return;
    const last=i===labels.length-1;
    const tx=el("text",{x:last?W-m.r:x(i),y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=lab;
  });
  series.forEach(s=>{
    const d=s.points.map((p,i)=>(i?"L":"M")+x(i).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
    el("path",{d,fill:"none",stroke:s.color,"stroke-width":1.9,"stroke-linejoin":"round","stroke-linecap":"round"},svg);
  });
}

function groupedBars(svg, years){
  const W=960,H=320,m={l:64,r:18,t:18,b:34};
  svg.innerHTML="";
  const vals=years.flatMap(d=>[d.a,d.b]);
  const {lo,hi,ticks}=niceTicks(Math.min(0,...vals),Math.max(0,...vals),5);
  const y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  const band=(W-m.l-m.r)/years.length;
  const bw=Math.min(26,band*0.34);
  ticks.forEach(t=>{
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.35:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const zero=y(0);
  years.forEach((d,i)=>{
    const cx=m.l+band*(i+0.5);
    [[d.a,"var(--a)",-1],[d.b,"var(--b)",1]].forEach(([v,color,side])=>{
      const yy=y(v);
      const r=el("rect",{x:cx+side*bw/2-(side<0?bw:0),y:Math.min(yy,zero),
        width:bw,height:Math.max(1,Math.abs(yy-zero)),fill:color,rx:1.5},svg);
      const t=el("title",{},r); t.textContent=`${d.year}：${fmt(v)} 元`;
    });
    const tx=el("text",{x:cx,y:H-m.b+16,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=d.year;
  });
}

function kpiCard(label, a, b, note){
  const li=document.createElement("li");
  const cls = v => String(v).length > 8 ? " sm" : "";
  li.innerHTML=`<div class="kpi-label">${label}</div>
    <div class="kpi-row"><span class="a${cls(a)}">${a}</span><span class="b${cls(b)}">${b}</span></div>
    <div class="kpi-note">${note||""}</div>`;
  return li;
}

function render(){
  const A=DATA.a, B=DATA.b;
  const k=document.getElementById("kpis");
  [
    ["总盈亏(元)", fmt(A.total_pnl), fmt(B.total_pnl), `B 是 A 的 ${(B.total_pnl/A.total_pnl).toFixed(2)} 倍`],
    ["胜率", pct(A.win_rate), pct(B.win_rate), `盈利轮数 ${Math.round(A.win_rate*A.rounds)}/${A.rounds} · ${Math.round(B.win_rate*B.rounds)}/${B.rounds}`],
    ["盈亏比", A.profit_loss_ratio.toFixed(2), B.profit_loss_ratio.toFixed(2), `保本胜率 ${pct(1/(1+A.profit_loss_ratio))} · ${pct(1/(1+B.profit_loss_ratio))}`],
    ["最大回撤(元)", fmt(A.max_drawdown), fmt(B.max_drawdown), `Calmar ${(A.total_pnl/A.max_drawdown).toFixed(2)} · ${(B.total_pnl/B.max_drawdown).toFixed(2)}`],
    ["平均每轮(元)", fmt(A.avg_pnl), fmt(B.avg_pnl), `轮数 ${A.rounds} · ${B.rounds}`],
    ["收益/风险", pct(A.avg_return_on_risk), pct(B.avg_return_on_risk), "每轮盈亏 ÷ 最大潜在亏损"],
    ["平均最大风险(元)", fmt(A.avg_risk), fmt(B.avg_risk), "价差宽度 − 权利金"],
    ["单轮最佳(元)", fmt(A.best_round), fmt(B.best_round), "元/张价差"],
    ["单轮最差(元)", fmt(A.worst_round), fmt(B.worst_round), "元/张价差"],
    ["日均盈亏(元)", fmt(A.daily.avg,1), fmt(B.daily.avg,1), `日波动 ${fmt(A.daily.std)} · ${fmt(B.daily.std)}`],
    ["交易笔数", fmt(A.trades), fmt(B.trades), "每张价差：A 开平各两次，B 只开仓"],
  ].forEach(x=>k.appendChild(kpiCard(...x)));

  document.getElementById("cap-equity").textContent =
    `A 累计 ${fmt(A.total_pnl)} 元、B 累计 ${fmt(B.total_pnl)} 元；曲线在 2018、2022、2023 同步回撤，` +
    `日盈亏相关系数 ${DATA.corr.toFixed(2)}——两套策略是同一个风险敞口的不同持有方式，不能互相分散。`;

  equityChart(document.getElementById("chart-equity"),
    [{color:"var(--a)",points:DATA.equity.map(p=>[p[0],p[1]])},
     {color:"var(--b)",points:DATA.equity.map(p=>[p[0],p[2]])}]);
  groupedBars(document.getElementById("chart-yearly"), DATA.years);

  // 指标对照
  const tb=document.querySelector("#table-compare tbody");
  DATA.metrics.forEach(m=>{
    const tr=document.createElement("tr");
    tr.innerHTML=`<th scope="row">${m.name}</th>
      <td class="colA">${m.a}</td><td class="colB">${m.b}</td><td>${m.diff||""}</td>`;
    tb.appendChild(tr);
  });

  // 分年度
  const yb=document.querySelector("#table-yearly tbody");
  DATA.years.forEach(d=>{
    const tr=document.createElement("tr");
    const diff=d.b-d.a;
    tr.innerHTML=`<th scope="row">${d.year}</th>
      <td class="${d.a>=0?"pos":"neg"}">${fmt(d.a)}</td>
      <td class="${d.b>=0?"pos":"neg"}">${fmt(d.b)}</td>
      <td>${pct(d.a_win)}</td><td>${pct(d.b_win)}</td>
      <td class="${diff>=0?"pos":"neg"}">${fmt(diff)}</td>`;
    yb.appendChild(tr);
  });

  // 手续费
  const fb=document.querySelector("#table-fee tbody");
  DATA.fees.forEach(f=>{
    const tr=document.createElement("tr");
    tr.innerHTML=`<th scope="row">${f.fee.toFixed(1)}${f.fee===0?' · 基准':(f.est?' · 估算':'')}</th>
      <td>${fmt(f.a_fee)}</td><td class="${f.a>=0?"pos":"neg"}">${fmt(f.a)}</td>
      <td>${fmt(f.b_fee)}</td><td class="${f.b>=0?"pos":"neg"}">${fmt(f.b)}</td>`;
    fb.appendChild(tr);
  });

  // 移动端标签
  document.querySelectorAll("table").forEach(t=>{
    const heads=[...t.querySelectorAll("thead th")].map(th=>th.textContent.trim());
    t.querySelectorAll("tbody tr").forEach(tr=>{
      [...tr.children].forEach((c,i)=>c.style.setProperty("--label",JSON.stringify(heads[i]||"")));
    });
  });
}
render();
</script>
</body>
</html>
"""


def load(tag):
    s = json.load(open(os.path.join(OUT, f"{tag}_summary.json"), encoding="utf-8"))["summary"]
    r = list(csv.DictReader(open(os.path.join(OUT, f"{tag}_rounds.csv"), encoding="utf-8")))
    d = {x["trade_date"]: float(x["pnl_yuan"])
         for x in csv.DictReader(open(os.path.join(OUT, f"{tag}_daily.csv"), encoding="utf-8"))}
    return s, r, d


def main():
    sa, ra, da = load(A)
    sb, rb, db = load(B)

    dates = sorted(set(da) | set(db))
    ca = cb = 0.0
    equity = []
    for d in dates:
        ca += da.get(d, 0.0)
        cb += db.get(d, 0.0)
        equity.append([d, round(ca, 2), round(cb, 2)])

    # 相关系数
    common = sorted(set(da) & set(db))
    xa = [da[d] for d in common]
    xb = [db[d] for d in common]
    n = len(common)
    ma, mb = sum(xa) / n, sum(xb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / n
    sda = (sum((x - ma) ** 2 for x in xa) / n) ** 0.5
    sdb = (sum((y - mb) ** 2 for y in xb) / n) ** 0.5
    corr = cov / (sda * sdb)

    years = []
    for y in sorted(set(sa["yearly"]) | set(sb["yearly"])):
        ya = sa["yearly"].get(y, {})
        yb = sb["yearly"].get(y, {})
        years.append({"year": y, "a": ya.get("pnl", 0), "b": yb.get("pnl", 0),
                      "a_win": ya.get("win_rate"), "b_win": yb.get("win_rate")})

    avg_risk_a = sum(float(r["risk_yuan"]) for r in ra) / len(ra)
    avg_risk_b = sum(float(r["risk_yuan"]) for r in rb) / len(rb)
    trades_a, trades_b = len(ra) * 4, len(rb) * 2

    def pnl_at_fee(rounds, legs, fee):
        return sum(float(r["gross_pnl_yuan"]) for r in rounds) - len(rounds) * legs * fee

    def fee_run(tag):
        """实际跑出来的含费结果 (存在则用, 否则 None)"""
        try:
            return json.load(open(os.path.join(OUT, f"{tag}_summary.json"), encoding="utf-8"))["summary"]
        except FileNotFoundError:
            return None

    fees = []
    for fee in (0, 2, 5, 10):
        if fee == 0:
            fees.append({"fee": 0, "a": sa["total_pnl"], "a_fee": 0.0,
                         "b": sb["total_pnl"], "b_fee": 0.0, "est": False})
            continue
        fa = fee_run(f"bt_2015-03-02_2026-11-27_fee{fee}") if fee < 10 else None
        fb = fee_run(f"bt_exp_2015-03-02_2026-11-27_fee{fee}") if fee < 10 else None
        if fa and fb:
            fees.append({"fee": fee, "a": fa["total_pnl"], "a_fee": fa["total_fee"],
                         "b": fb["total_pnl"], "b_fee": fb["total_fee"], "est": False})
        else:   # 10 元/张没有实跑, 用解析式估算
            fees.append({"fee": fee,
                         "a": round(pnl_at_fee(ra, 4, fee), 2), "a_fee": round(len(ra) * 4 * fee, 2),
                         "b": round(pnl_at_fee(rb, 2, fee), 2), "b_fee": round(len(rb) * 2 * fee, 2),
                         "est": True})

    metrics = [
        {"name": "轮数", "a": f"{sa['rounds']}", "b": f"{sb['rounds']}"},
        {"name": "总盈亏(元)", "a": f"{sa['total_pnl']:,.0f}", "b": f"{sb['total_pnl']:,.0f}",
         "diff": f"+{sb['total_pnl'] - sa['total_pnl']:,.0f}"},
        {"name": "平均每轮(元)", "a": f"{sa['avg_pnl']:,.1f}", "b": f"{sb['avg_pnl']:,.1f}"},
        {"name": "胜率", "a": f"{sa['win_rate'] * 100:.1f}%", "b": f"{sb['win_rate'] * 100:.1f}%"},
        {"name": "盈亏比(均盈/均亏)", "a": f"{sa['profit_loss_ratio']:.2f}", "b": f"{sb['profit_loss_ratio']:.2f}"},
        {"name": "保本胜率", "a": f"{1 / (1 + sa['profit_loss_ratio']) * 100:.1f}%",
         "b": f"{1 / (1 + sb['profit_loss_ratio']) * 100:.1f}%"},
        {"name": "盈利因子", "a": f"{sa['profit_factor']:.2f}", "b": f"{sb['profit_factor']:.2f}"},
        {"name": "最大回撤(元)", "a": f"{sa['max_drawdown']:,.0f}", "b": f"{sb['max_drawdown']:,.0f}"},
        {"name": "总盈亏 / 最大回撤", "a": f"{sa['total_pnl'] / sa['max_drawdown']:.2f}",
         "b": f"{sb['total_pnl'] / sb['max_drawdown']:.2f}"},
        {"name": "平均最大风险(元)", "a": f"{avg_risk_a:,.0f}", "b": f"{avg_risk_b:,.0f}"},
        {"name": "累计盈亏 / 累计风险", "a": f"{sa['total_pnl'] / (avg_risk_a * len(ra)) * 100:.1f}%",
         "b": f"{sb['total_pnl'] / (avg_risk_b * len(rb)) * 100:.1f}%"},
        {"name": "交易笔数", "a": f"{trades_a}", "b": f"{trades_b}", "diff": f"−{trades_a - trades_b}"},
        {"name": "单笔盈亏(元)", "a": f"{sa['total_pnl'] / trades_a:,.2f}",
         "b": f"{sb['total_pnl'] / trades_b:,.2f}"},
        {"name": "日均盈亏(元)", "a": f"{sa['daily']['avg']:.2f}", "b": f"{sb['daily']['avg']:.2f}"},
        {"name": "日盈亏标准差(元)", "a": f"{sa['daily']['std']:.1f}", "b": f"{sb['daily']['std']:.1f}"},
        {"name": "日盈亏信噪比(年化)", "a": f"{sa['daily']['avg'] / sa['daily']['std'] * 252 ** 0.5:.2f}",
         "b": f"{sb['daily']['avg'] / sb['daily']['std'] * 252 ** 0.5:.2f}"},
        {"name": "上涨日占比", "a": f"{sa['daily']['positive_ratio'] * 100:.1f}%",
         "b": f"{sb['daily']['positive_ratio'] * 100:.1f}%"},
        {"name": "最长连赢 / 连亏", "a": f"{sa['max_win_streak']} / {sa['max_loss_streak']}",
         "b": f"{sb['max_win_streak']} / {sb['max_loss_streak']}"},
        {"name": "单轮最佳(元)", "a": f"{sa['best_round']:,.0f}", "b": f"{sb['best_round']:,.0f}"},
        {"name": "单轮最差(元)", "a": f"{sa['worst_round']:,.0f}", "b": f"{sb['worst_round']:,.0f}"},
        {"name": "累计权利金(元)", "a": f"{sum(float(r['credit_yuan']) for r in ra):,.0f}",
         "b": f"{sum(float(r['credit_yuan']) for r in rb):,.0f}"},
    ]

    payload = {
        "a": {"total_pnl": sa["total_pnl"], "rounds": sa["rounds"], "win_rate": sa["win_rate"],
              "profit_loss_ratio": sa["profit_loss_ratio"], "max_drawdown": sa["max_drawdown"],
              "avg_pnl": sa["avg_pnl"], "avg_return_on_risk": sa["avg_return_on_risk"],
              "avg_risk": avg_risk_a, "best_round": sa["best_round"], "worst_round": sa["worst_round"],
              "daily": sa["daily"], "trades": trades_a},
        "b": {"total_pnl": sb["total_pnl"], "rounds": sb["rounds"], "win_rate": sb["win_rate"],
              "profit_loss_ratio": sb["profit_loss_ratio"], "max_drawdown": sb["max_drawdown"],
              "avg_pnl": sb["avg_pnl"], "avg_return_on_risk": sb["avg_return_on_risk"],
              "avg_risk": avg_risk_b, "best_round": sb["best_round"], "worst_round": sb["worst_round"],
              "daily": sb["daily"], "trades": trades_b},
        "equity": equity,
        "years": years,
        "metrics": metrics,
        "fees": fees,
        "corr": corr,
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "strategy_compare.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
