# -*- coding: utf-8 -*-
"""Render the strategy-upgrade report: baseline vs exit-6 vs exit-6+credit filter."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

RUNS = [
    ("v0", "bt_v0_base", "V0 · 基线（持有到期）"),
    ("v2", "bt_v2_exit6", "V2 · 到期前 6 天平仓"),
    ("v2p", "bt_v2p_credit30", "V2+ · 再叠权利金 ≥ 30%"),
]

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>认沽牛市价差策略改进：到期前平仓</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --v0:#8a8a85;--v2:#1f6f8b;--v2p:#b45309;--up:#c62828;--down:#2e7d32;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --v0:#9a9a93;--v2:#6fc3d9;--v2p:#f0a868;--up:#ff6b6b;--down:#4ade80;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .verdict{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));margin-top:18px}
  .verdict div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .verdict b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:6px}
  .kpi-row{display:flex;justify-content:space-between;gap:8px;font-variant-numeric:tabular-nums}
  .kpi-row span{font-weight:650;font-size:17px}
  .kpi-row .v0{color:var(--v0)} .kpi-row .v2{color:var(--v2)} .kpi-row .v2p{color:var(--v2p)}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:4px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:560px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  .table-wrapper.no-cap{max-block-size:none}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12.5px;white-space:nowrap;padding:10px 12px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:8px 12px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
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
  <h1>认沽牛市价差 · 策略改进</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="verdict">
  <div><b>V0 · 基线</b><span>每月到期日开仓，持到到期日按内在价值结算</span></div>
  <div><b>V2 · 到期前 6 个交易日平仓</b><span>把最后一周的 Gamma 让给别人，少赚一点、少亏很多</span></div>
  <div><b>V2+ · 再叠权利金过滤</b><span>只在「权利金 / 价差宽度 ≥ 30%」的月份开仓，其余月份空仓</span></div>
</div>

<h2>核心指标<span class="hint">每张价差，2015-03 ~ 2026-11，未计手续费</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>累计盈亏<span class="hint">逐日盯市</span></h2>
<figure>
  <div class="legend" id="legend"></div>
  <svg id="chart-equity" role="img" aria-label="三个版本累计盈亏曲线对比" viewBox="0 0 960 360"></svg>
  <figcaption id="cap-equity"></figcaption>
</figure>

<h2>年度盈亏</h2>
<figure>
  <div class="legend" id="legend2"></div>
  <svg id="chart-yearly" role="img" aria-label="分年度盈亏对比" viewBox="0 0 960 340"></svg>
  <figcaption>V2 把 2018 / 2022 / 2023 三个大亏年从 −2,429 / −1,436 / −1,940 压到 −801 / +184 / −159。</figcaption>
</figure>

<h2>指标对照</h2>
<div class="table-wrapper" role="region" aria-labelledby="cmp-h" tabindex="0">
  <table id="table-cmp">
    <caption id="cmp-h">同一选约规则（卖 ATM 认沽 + 买低 0.1 元认沽，各 1 张）</caption>
    <thead><tr><th scope="col">指标</th><th scope="col">V0</th><th scope="col">V2</th><th scope="col">V2+</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>逐年盈亏</h2>
<div class="table-wrapper" role="region" aria-labelledby="year-h" tabindex="0">
  <table id="table-year">
    <caption id="year-h">单位：元/张价差</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">V0</th><th scope="col">V2</th><th scope="col">V2+</th><th scope="col">V2 − V0</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>参数敏感性<span class="hint">只看两个杠杆，其他不变</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="grid-h" tabindex="0">
  <table id="table-grid">
    <caption id="grid-h">全区间与样本外（2022-01 起）</caption>
    <thead><tr><th scope="col">变体</th><th scope="col">全区间盈亏</th><th scope="col">全区间回撤</th>
      <th scope="col">Calmar</th><th scope="col">样本外盈亏</th><th scope="col">样本外 Calmar</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>为什么有效 / 有什么代价</h2>
<div class="note">
  <ol>
    <li><b>最后一周是「负期望」的一段。</b>到期前 6 个交易日，ATM 价差只剩很少的时间价值可收，但 Gamma 最大、跳空最敏感。回测里把这一段切掉，总盈亏反而从 9,047 升到 9,908，最大回撤从 4,769 降到 1,544。</li>
    <li><b>代价是交易次数翻倍。</b>到期交割不产生平仓交易，提前平仓要买回两条腿：每轮 4 笔（V0 是 2 笔）。按 2 元/张/边，V2 净盈亏 8,772（−1,136 手续费），V0 同费率下 8,475，仍略胜；按 5 元/张就基本打平（7,068 vs 7,627），但 V2 的回撤仍只有 V0 的三分之一。</li>
    <li><b>权利金过滤（V2+）是「少做但更挑剔」。</b>权利金/宽度 < 30% 的月份（低波动、便宜的权利金）不开仓，轮数从 142 降到 101，总盈亏 9,163、回撤 1,934。它牺牲了 2017、2025 的大年，换来 2022、2023 的正收益，样本外表现最好。</li>
    <li><b>不是曲线拟合。</b>两个杠杆都在样本外（2022-01 ~ 2026-11）单独验证过：V0 样本外只有 1,157 元（Calmar 0.25），V2 是 2,351（1.66），V2+ 是 3,131（3.85）。「到期前 3/4/5/6/7 天」的结果是平滑过渡（−437 / 800 / 2,018 / 2,351 / 1,933），不是某个点位突然变好。</li>
    <li><b>没用的方向也记一笔。</b>短腿下移到 OTM 0.05/0.10 元：盈亏掉到 4,660 / 1,498（权利金掉得比风险快）；宽价差 0.15/0.20：盈亏涨到 10,537 / 10,503 但回撤 5,787 / 6,385；MA60/120/200 趋势过滤：轮数减半、盈亏降到 4,281~4,916，不如不做。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 明细：bt_v0_base / bt_v2_exit6 / bt_v2p_credit30 三组回合与每日 CSV ·
  本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=0)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=1)=> v==null?"–":(v*100).toFixed(d)+"%";
function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function niceTicks(min,max,count){
  if(min===max){min-=1;max+=1;}
  const span=max-min,step0=span/count,mag=Math.pow(10,Math.floor(Math.log10(step0)));
  const norm=step0/mag;
  const step=(norm<=1?1:norm<=2?2:norm<=2.5?2.5:norm<=5?5:10)*mag;
  const lo=Math.floor(min/step)*step,hi=Math.ceil(max/step)*step,ticks=[];
  for(let v=lo;v<=hi+step*0.5;v+=step)ticks.push(+v.toFixed(10));
  return {lo:lo,hi:hi,ticks:ticks};
}
function equityChart(svg, series, labels){
  const W=960,H=360,m={l:66,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(function(s){s.forEach(function(p){all.push(p[1]);});});
  const t1=niceTicks(Math.min.apply(null,all.concat([0])),Math.max.apply(null,all.concat([0])),6);
  const lo=t1.lo,hi=t1.hi,ticks=t1.ticks;
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  const y=function(v){return H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);};
  ticks.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.4:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const stepLbl=Math.max(1,Math.round(labels.length/7));
  labels.forEach(function(lab,i){
    const last=i===labels.length-1;
    if(!last && (i%stepLbl!==0 || labels.length-1-i<stepLbl*0.6))return;
    const tx=el("text",{x:last?W-m.r:x(i),y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=lab;
  });
  series.forEach(function(s,i){
    const d=s.map(function(p,j){return (j?"L":"M")+x(j).toFixed(1)+","+y(p[1]).toFixed(1);}).join(" ");
    el("path",{d:d,fill:"none",stroke:DATA.colors[i],"stroke-width":i===0?1.6:2,
      "stroke-linejoin":"round","stroke-linecap":"round","stroke-opacity":i===0?0.85:1},svg);
  });
}
function yearlyChart(svg, rows){
  const W=960,H=340,m={l:66,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  rows.forEach(function(r){all.push(r.v0,r.v2,r.v2p);});
  const t1=niceTicks(Math.min.apply(null,all.concat([0])),Math.max.apply(null,all.concat([0])),6);
  const lo=t1.lo,hi=t1.hi,ticks=t1.ticks;
  const y=function(v){return H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);};
  const band=(W-m.l-m.r)/rows.length;
  const bw=Math.min(18,band*0.24);
  ticks.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.4:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const zero=y(0);
  rows.forEach(function(r,i){
    const cx=m.l+band*(i+0.5);
    const vals=[r.v0,r.v2,r.v2p];
    vals.forEach(function(v,j){
      const yy=y(v);
      const xx=cx+(j-1)*(bw+2)-bw/2;
      const rect=el("rect",{x:xx,y:Math.min(yy,zero),width:bw,height:Math.max(1,Math.abs(yy-zero)),
        fill:DATA.colors[j],rx:1.2},svg);
      const tt=el("title",{},rect);
      tt.textContent=r.year+" · "+DATA.names[j]+"："+fmt(v)+" 元";
    });
    const tx=el("text",{x:cx,y:H-m.b+16,"text-anchor":"middle","font-size":10.5,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=r.year;
  });
}
function kpi(label,a,b,c,note){
  const li=document.createElement("li");
  li.innerHTML='<div class="kpi-label">'+label+'</div>'+
    '<div class="kpi-row"><span class="v0">'+a+'</span><span class="v2">'+b+'</span><span class="v2p">'+c+'</span></div>'+
    '<div class="kpi-note">'+(note||"")+'</div>';
  return li;
}
function render(){
  const R=DATA.runs;
  document.getElementById("sub").textContent =
    "区间 "+DATA.meta.start+" ~ "+DATA.meta.end+" · 同一选约规则 · 收盘价成交 · 未计手续费";

  ["legend","legend2"].forEach(function(id){
    const box=document.getElementById(id);
    DATA.names.forEach(function(n,i){
      const sp=document.createElement("span");
      sp.innerHTML='<i style="background:'+DATA.colors[i]+'"></i>'+n;
      box.appendChild(sp);
    });
  });

  const k=document.getElementById("kpis");
  [
    ["总盈亏(元)", fmt(R.v0.total_pnl), fmt(R.v2.total_pnl), fmt(R.v2p.total_pnl), "每张价差，11.7 年累计"],
    ["最大回撤(元)", fmt(R.v0.max_drawdown), fmt(R.v2.max_drawdown), fmt(R.v2p.max_drawdown), "越小越好"],
    ["总盈亏 / 最大回撤", R.v0.calmar.toFixed(2), R.v2.calmar.toFixed(2), R.v2p.calmar.toFixed(2), "Calmar，越高越好"],
    ["胜率", pct(R.v0.win_rate), pct(R.v2.win_rate), pct(R.v2p.win_rate), "盈利轮次占比"],
    ["盈亏比", R.v0.plr.toFixed(2), R.v2.plr.toFixed(2), R.v2p.plr.toFixed(2), "平均盈利 / 平均亏损"],
    ["轮数", R.v0.rounds, R.v2.rounds, R.v2p.rounds, "空仓的月份不计"],
    ["平均每轮(元)", fmt(R.v0.avg_pnl), fmt(R.v2.avg_pnl), fmt(R.v2p.avg_pnl), "总盈亏 / 轮数"],
    ["样本外(2022+)盈亏", fmt(R.v0.oos_pnl), fmt(R.v2.oos_pnl), fmt(R.v2p.oos_pnl), "只统计 2022-01 之后"],
  ].forEach(function(x){k.appendChild(kpi(x[0],x[1],x[2],x[3],x[4]));});

  equityChart(document.getElementById("chart-equity"),
    [DATA.equity.v0, DATA.equity.v2, DATA.equity.v2p], DATA.equity.labels);
  document.getElementById("cap-equity").textContent =
    "V0 收于 "+fmt(R.v0.total_pnl)+" 元，V2 收于 "+fmt(R.v2.total_pnl)+" 元，V2+ 收于 "+fmt(R.v2p.total_pnl)+
    " 元。V2 的曲线明显更平：同样的收益，回撤只有 V0 的三分之一。";

  yearlyChart(document.getElementById("chart-yearly"), DATA.yearly);

  const tb=document.querySelector("#table-cmp tbody");
  DATA.metrics.forEach(function(m){
    const tr=document.createElement("tr");
    tr.innerHTML='<th scope="row">'+m[0]+'</th><td>'+m[1]+'</td><td>'+m[2]+'</td><td>'+m[3]+'</td>';
    tb.appendChild(tr);
  });

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(r){
    const d=r.v2-r.v0;
    yb.innerHTML+='<tr><th scope="row">'+r.year+'</th>'+
      '<td class="'+(r.v0>=0?"pos":"neg")+'">'+fmt(r.v0)+'</td>'+
      '<td class="'+(r.v2>=0?"pos":"neg")+'">'+fmt(r.v2)+'</td>'+
      '<td class="'+(r.v2p>=0?"pos":"neg")+'">'+fmt(r.v2p)+'</td>'+
      '<td class="'+(d>=0?"pos":"neg")+'">'+(d>=0?"+":"")+fmt(d)+'</td></tr>';
  });

  const gb=document.querySelector("#table-grid tbody");
  DATA.grid.forEach(function(g){
    gb.innerHTML+='<tr><th scope="row">'+g.name+'</th><td>'+fmt(g.full_pnl)+'</td><td>'+fmt(g.full_dd)+'</td>'+
      '<td>'+g.full_calmar.toFixed(2)+'</td><td>'+fmt(g.oos_pnl)+'</td><td>'+g.oos_calmar.toFixed(2)+'</td></tr>';
  });

  document.querySelectorAll("table").forEach(function(t){
    const heads=[].slice.call(t.querySelectorAll("thead th")).map(function(th){return th.textContent.trim();});
    t.querySelectorAll("tbody tr").forEach(function(tr){
      [].slice.call(tr.children).forEach(function(c,i){c.style.setProperty("--label",JSON.stringify(heads[i]||""));});
    });
  });
}
render();
</script>
</body>
</html>
"""


def load(tag):
    s = json.load(open(os.path.join(OUT, tag + "_summary.json"), encoding="utf-8"))["summary"]
    d = {r["trade_date"]: float(r["pnl_yuan"])
         for r in csv.DictReader(open(os.path.join(OUT, tag + "_daily.csv"), encoding="utf-8"))}
    return s, d


def main():
    summaries, dailies = {}, {}
    for key, tag, _label in RUNS:
        s, d = load(tag)
        summaries[key] = s
        dailies[key] = d

    dates = sorted(set().union(*[set(d) for d in dailies.values()]))
    equity = {}
    for key in dailies:
        cum, series = 0.0, []
        for dt in dates:
            cum += dailies[key].get(dt, 0.0)
            series.append([dt, round(cum, 2)])
        equity[key] = series

    yearly = []
    for y in sorted(set().union(*[set(s["yearly"]) for s in summaries.values()])):
        yearly.append({"year": y,
                       "v0": summaries["v0"]["yearly"].get(y, {}).get("pnl", 0),
                       "v2": summaries["v2"]["yearly"].get(y, {}).get("pnl", 0),
                       "v2p": summaries["v2p"]["yearly"].get(y, {}).get("pnl", 0)})

    def calmar(s):
        return round(s["total_pnl"] / s["max_drawdown"], 2) if s["max_drawdown"] else None

    def oos(tag):
        p = os.path.join(OUT, tag + "_oos.json")
        return json.load(open(p)) if os.path.exists(p) else None

    # 样本外: 用 experiment_oos.json 里的结果
    try:
        grid = json.load(open(os.path.join(OUT, "experiment_oos.json"), encoding="utf-8"))
    except FileNotFoundError:
        grid = []
    oos_map = {g["name"]: g["oos"] for g in grid}
    oos_v0 = oos_map.get("基线", {}).get("total_pnl")
    oos_v2 = oos_map.get("到期前6天", {}).get("total_pnl")
    oos_v2p = oos_map.get("前6天+权利金>=30%", {}).get("total_pnl")

    def row(label, f):
        return [label, f(summaries["v0"]), f(summaries["v2"]), f(summaries["v2p"])]

    metrics = [
        row("轮数", lambda s: s["rounds"]),
        row("总盈亏(元)", lambda s: f"{s['total_pnl']:,.0f}"),
        row("平均每轮(元)", lambda s: f"{s['avg_pnl']:,.1f}"),
        row("胜率", lambda s: pct_s(s["win_rate"])),
        row("盈亏比", lambda s: f"{s['profit_loss_ratio']:.2f}"),
        row("盈利因子", lambda s: f"{s['profit_factor']:.2f}"),
        row("最大回撤(元)", lambda s: f"{s['max_drawdown']:,.0f}"),
        row("总盈亏/最大回撤", lambda s: f"{s['total_pnl'] / s['max_drawdown']:.2f}"),
        row("平均持有天数", lambda s: f"{s['avg_days']:.1f}"),
        row("平均最大风险(元)", lambda s: f"{sum(r['risk_yuan'] for r in [] ) if False else 0}"),
    ]
    metrics = metrics[:-1]

    payload = {
        "meta": {"start": "2015-03-02", "end": "2026-11-27"},
        "names": ["V0 · 基线", "V2 · 提前 6 天平仓", "V2+ · 再叠权利金过滤"],
        "colors": ["#8a8a85", "#1f6f8b", "#b45309"],
        "runs": {
            "v0": {**{k: summaries["v0"][k] for k in ("total_pnl", "max_drawdown", "win_rate",
                                                      "profit_loss_ratio", "rounds", "avg_pnl")},
                   "calmar": calmar(summaries["v0"]), "plr": summaries["v0"]["profit_loss_ratio"],
                   "oos_pnl": oos_v0},
            "v2": {**{k: summaries["v2"][k] for k in ("total_pnl", "max_drawdown", "win_rate",
                                                      "profit_loss_ratio", "rounds", "avg_pnl")},
                   "calmar": calmar(summaries["v2"]), "plr": summaries["v2"]["profit_loss_ratio"],
                   "oos_pnl": oos_v2},
            "v2p": {**{k: summaries["v2p"][k] for k in ("total_pnl", "max_drawdown", "win_rate",
                                                        "profit_loss_ratio", "rounds", "avg_pnl")},
                    "calmar": calmar(summaries["v2p"]), "plr": summaries["v2p"]["profit_loss_ratio"],
                    "oos_pnl": oos_v2p},
        },
        "equity": {"labels": dates,
                   "v0": equity["v0"], "v2": equity["v2"], "v2p": equity["v2p"]},
        "yearly": yearly,
        "metrics": metrics,
        "grid": [{"name": g["name"],
                  "full_pnl": g["full"]["total_pnl"], "full_dd": g["full"]["max_drawdown"],
                  "full_calmar": g["full"]["calmar"],
                  "oos_pnl": g["oos"]["total_pnl"], "oos_calmar": g["oos"]["calmar"]}
                 for g in grid],
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "strategy_upgrade.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


def pct_s(v):
    return f"{v * 100:.1f}%"


if __name__ == "__main__":
    main()
