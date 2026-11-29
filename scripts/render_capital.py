# -*- coding: utf-8 -*-
"""Render the capital-constrained report (3000 initial, 1000 margin, 50% capital)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>资金约束回测：初始 3000 元，1/2 资金做保证金</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --v2:#1f6f8b;--v2p:#b45309;--up:#c62828;--down:#2e7d32;--accent:#8a6d3b;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --v2:#6fc3d9;--v2p:#f0a868;--up:#ff6b6b;--down:#4ade80;--accent:#d4b483;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .rules{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));margin-top:18px}
  .rules div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .rules b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:6px}
  .kpi-row{display:flex;justify-content:space-between;gap:8px;font-variant-numeric:tabular-nums}
  .kpi-row span{font-weight:650;font-size:19px}
  .kpi-row .v2{color:var(--v2)} .kpi-row .v2p{color:var(--v2p)}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:4px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:560px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  .no-cap{max-block-size:none}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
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
  .warn{background:color-mix(in srgb, var(--up) 8%, transparent)}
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
  <h1>资金约束下的认沽牛市价差</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="rules">
  <div><b>初始资金</b><span>3,000 元</span></div>
  <div><b>每组保证金</b><span>1,000 元（卖 1 张 ATM 认沽 + 买 1 张低 0.1 元认沽）</span></div>
  <div><b>开仓手数</b><span>组数 = ⌊ 50% × 开仓时资金 ÷ 1,000 ⌋（至少 1 组）</span></div>
  <div><b>策略</b><span>V2：到期前 6 个交易日平仓；V2+：再加权利金 ≥ 30% 过滤</span></div>
</div>

<h2>核心指标<span class="hint">2015-03 ~ 2026-11，未计手续费</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>资金曲线<span class="hint">对数坐标，逐日盯市</span></h2>
<figure>
  <div class="legend"><span><i style="background:var(--v2)"></i>V2 · 到期前 6 天平仓</span>
                      <span><i style="background:var(--v2p)"></i>V2+ · 权利金 ≥ 30%</span></div>
  <svg id="chart-equity" role="img" aria-label="资金曲线（对数坐标）" viewBox="0 0 960 380"></svg>
  <figcaption id="cap-equity"></figcaption>
</figure>

<h2>回撤<span class="hint">相对历史最高资金</span></h2>
<figure>
  <svg id="chart-dd" role="img" aria-label="资金回撤曲线" viewBox="0 0 960 240"></svg>
  <figcaption id="cap-dd"></figcaption>
</figure>

<h2>手数变化<span class="hint">V2 每次开仓的组数（= 手数）</span></h2>
<figure>
  <svg id="chart-lots" role="img" aria-label="每次开仓的组数变化" viewBox="0 0 960 240"></svg>
  <figcaption id="cap-lots"></figcaption>
</figure>

<h2>逐年</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="year-h" tabindex="0">
  <table id="table-year">
    <caption id="year-h">V2 的年末资金、年度收益与手数</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">年末资金</th><th scope="col">年度收益</th>
      <th scope="col">轮数</th><th scope="col">平均手数</th><th scope="col">最大手数</th>
      <th scope="col">V2+ 年末资金</th><th scope="col">V2+ 年度收益</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>口径敏感性</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="sens-h" tabindex="0">
  <table id="table-sens">
    <caption id="sens-h">同一策略在不同资金管理口径下的结果（初始 3,000 元）</caption>
    <thead><tr><th scope="col">口径</th><th scope="col">期末资金</th><th scope="col">总收益率</th>
      <th scope="col">年化</th><th scope="col">最大回撤(元)</th><th scope="col">最大回撤(%)</th>
      <th scope="col">平均手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>逐轮明细<span class="hint">V2，共 <span id="n-rounds"></span> 轮</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="round-h" tabindex="0">
  <table id="table-rounds">
    <caption id="round-h">每轮开仓时的资金、手数与盈亏</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓</th><th scope="col">平仓</th>
      <th scope="col">开仓资金</th><th scope="col">手数</th><th scope="col">保证金占用</th>
      <th scope="col">盈亏(元)</th><th scope="col">平仓后资金</th><th scope="col">单轮收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>这组参数意味着什么</h2>
<div class="note">
  <ol>
    <li><b>单轮最大亏损 ≈ 资金的 35%。</b>0.1 元宽的价差，最大亏损约 700 元/组，是 1,000 元保证金的 70%；而保证金占总资金的 50%，所以一轮打满就是 −35%。2022-02-23 那轮（14 组）实际亏了 10,514 元，−35.6%。</li>
    <li><b>复利是双刃剑。</b>3,000 元滚到 58,580 元（18.5 倍，年化 28.8%），但代价是 58.5% 的最大回撤（2021-12 至 2022-10）。前期手数小、回撤绝对值小，后期手数大了，单轮波动就是几万元。</li>
    <li><b>手续费在复利下非常致命。</b>按 2 元/张/边，每轮 4 笔 × 手数，全周期手续费约 1.1 万元；期末资金从 58,580 掉到 23,438（年化 28.8% → 19.1%）。手数越大，费用吃掉的复利越多。</li>
    <li><b>全仓（100% 做保证金）反而更差：</b>期末 32,333、最大回撤 95.7%——单轮可以亏掉 70% 资金，几次连亏就把复利打断了。固定 1 手最稳：期末 12,908、最大回撤 36.6%，但年化只有 13.2%。</li>
    <li><b>口径限制：</b>未计滑点与冲击成本（大资金下 ATM 价差的买卖价差会变宽）；保证金按固定 1,000 元/组，未考虑交易所按标的波动调整组合保证金；最后一轮（2026-11-25 开仓、仅 2 天）是区间截断，已计入结果。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 逐轮明细：output/bt_v2_capital_rounds.csv ·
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
function logTicks(min,max){
  const out=[];
  const lo=Math.floor(Math.log10(min)), hi=Math.ceil(Math.log10(max));
  for(let e=lo;e<=hi;e++){
    [1,2,3,5].forEach(function(m){
      const v=m*Math.pow(10,e);
      if(v>=min*0.98 && v<=max*1.02) out.push(v);
    });
  }
  return out;
}
function equityChart(svg, series, labels){
  const W=960,H=380,m={l:70,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(function(s){s.forEach(function(p){all.push(p[1]);});});
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.95), hi=Math.log10(maxV*1.05);
  const y=function(v){return H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  logTicks(minV,maxV).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":0.12,"stroke-width":1},svg);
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
    el("path",{d:d,fill:"none",stroke:DATA.colors[i],"stroke-width":1.9,
      "stroke-linejoin":"round","stroke-linecap":"round"},svg);
  });
}
function ddChart(svg, eq, labels){
  const W=960,H=240,m={l:64,r:20,t:16,b:30};
  svg.innerHTML="";
  let peak=eq[0][1], dds=[];
  eq.forEach(function(p){
    peak=Math.max(peak,p[1]);
    dds.push([p[0],(p[1]-peak)/peak*100]);
  });
  const minV=Math.min.apply(null,dds.map(function(d){return d[1];}));
  const y=function(v){return m.t+(0-v)/(0-minV||1)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/dds.length*(W-m.l-m.r);};
  [0,minV/2,minV].forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.35:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t.toFixed(0)+"%";
  });
  const stepLbl=Math.max(1,Math.round(labels.length/7));
  labels.forEach(function(lab,i){
    const last=i===labels.length-1;
    if(!last && (i%stepLbl!==0 || labels.length-1-i<stepLbl*0.6))return;
    const tx=el("text",{x:last?W-m.r:x(i),y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=lab;
  });
  const d=dds.map(function(p,j){return (j?"L":"M")+x(j).toFixed(1)+","+y(p[1]).toFixed(1);}).join(" ");
  el("path",{d:d+" L"+x(dds.length-1).toFixed(1)+","+y(0)+" L"+x(0).toFixed(1)+","+y(0)+" Z",
    fill:"var(--down)","fill-opacity":0.15,stroke:"none"},svg);
  el("path",{d:d,fill:"none",stroke:"var(--down)","stroke-width":1.4},svg);
}
function lotsChart(svg, rows){
  const W=960,H=240,m={l:56,r:20,t:16,b:30};
  svg.innerHTML="";
  const lots=rows.map(function(r){return r.lots;});
  const maxL=Math.max.apply(null,lots);
  const y=function(v){return H-m.b-v/maxL*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/rows.length*(W-m.l-m.r);};
  const ticks=[]; for(let i=0;i<=4;i++) ticks.push(Math.round(maxL*i/4));
  ticks.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t;
  });
  let d="";
  rows.forEach(function(r,i){
    const xx=x(i), yy=y(r.lots);
    d += (i? "L":"M") + xx.toFixed(1)+","+yy.toFixed(1);
  });
  el("path",{d:d,fill:"none",stroke:"var(--accent)","stroke-width":1.6},svg);
  rows.forEach(function(r,i){
    if(i%12) return;
    const tx=el("text",{x:x(i),y:H-m.b+16,"text-anchor":"middle","font-size":10.5,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=r.entry.slice(0,7);
  });
}
function kpi(label,a,b,note){
  const li=document.createElement("li");
  li.innerHTML='<div class="kpi-label">'+label+'</div>'+
    '<div class="kpi-row"><span class="v2">'+a+'</span><span class="v2p">'+b+'</span></div>'+
    '<div class="kpi-note">'+(note||"")+'</div>';
  return li;
}
function render(){
  const V2=DATA.runs.v2, V2P=DATA.runs.v2p;
  document.getElementById("sub").textContent =
    "初始资金 3,000 元 · 每组保证金 1,000 元 · 组数 = ⌊50% × 资金 ÷ 1,000⌋ · "+
    DATA.meta.start+" ~ "+DATA.meta.end+" · 未计手续费";

  const k=document.getElementById("kpis");
  [
    ["期末资金(元)", fmt(V2.final), fmt(V2P.final), "3,000 元起，未计手续费"],
    ["总收益率", pct(V2.total_return), pct(V2P.total_return), "期末 / 期初 − 1"],
    ["年化收益", pct(V2.cagr), pct(V2P.cagr), "11.7 年复合"],
    ["最大回撤", pct(V2.max_dd_pct), pct(V2P.max_dd_pct), V2.dd_pct_peak_at+" → "+V2.dd_pct_at],
    ["最大回撤(元)", fmt(V2.max_dd), fmt(V2P.max_dd), V2.dd_peak_at+" → "+V2.dd_at],
    ["单轮最大亏损(元)", fmt(V2.max_loss_round), fmt(V2P.max_loss_round), "复利下最大的一次单轮亏损"],
    ["平均 / 最大手数", V2.lots_avg.toFixed(1)+" / "+V2.lots_max, V2P.lots_avg.toFixed(1)+" / "+V2P.lots_max, "期末 "+V2.lots_last+" / "+V2P.lots_last+" 手"],
    ["轮数 / 空仓", V2.rounds+" / "+V2.skipped, V2P.rounds+" / "+V2P.skipped, "空仓=资金不足 2,000 元"],
  ].forEach(function(x){k.appendChild(kpi(x[0],x[1],x[2],x[3]));});

  equityChart(document.getElementById("chart-equity"),
    [DATA.equity.v2, DATA.equity.v2p], DATA.equity.labels);
  document.getElementById("cap-equity").textContent =
    "V2 从 3,000 元滚到 "+fmt(V2.final)+" 元，V2+ 滚到 "+fmt(V2P.final)+" 元；纵轴是对数坐标，每格代表同样的倍数。";

  ddChart(document.getElementById("chart-dd"), DATA.equity.v2, DATA.equity.labels);
  document.getElementById("cap-dd").textContent =
    "V2 最大回撤 "+pct(V2.max_dd_pct)+"（"+V2.dd_pct_peak_at+" 高点 → "+V2.dd_pct_at+" 低点）；"+
    "金额上的最大回撤是 "+fmt(V2.max_dd)+" 元（"+V2.dd_peak_at+" → "+V2.dd_at+"），发生在手数最大的一段。";

  lotsChart(document.getElementById("chart-lots"), DATA.runs.v2.rows);
  document.getElementById("cap-lots").textContent =
    "手数随资金增长：从 1 手起步，期末 "+V2.lots_last+" 手；最大 "+V2.lots_max+" 手。每次开仓按当时资金的 50% 计算保证金。";

  const yb=document.querySelector("#table-year tbody");
  Object.keys(V2.yearly).forEach(function(y){
    const a=V2.yearly[y], b=(V2P.yearly||{})[y]||{};
    yb.innerHTML+='<tr><th scope="row">'+y+'</th><td>'+fmt(a.cap_end)+'</td>'+
      '<td class="'+(a.ret>=0?"pos":"neg")+'">'+pct(a.ret)+'</td>'+
      '<td>'+a.rounds+'</td><td>'+a.lots_avg+'</td><td>'+a.lots_max+'</td>'+
      '<td>'+fmt(b.cap_end)+'</td><td class="'+((b.ret||0)>=0?"pos":"neg")+'">'+(b.ret==null?"–":pct(b.ret))+'</td></tr>';
  });

  const sb=document.querySelector("#table-sens tbody");
  DATA.sens.forEach(function(s){
    sb.innerHTML+='<tr><th scope="row">'+s.label+'</th><td>'+fmt(s.final)+'</td>'+
      '<td class="'+(s.ret>=0?"pos":"neg")+'">'+pct(s.ret)+'</td><td>'+pct(s.cagr)+'</td>'+
      '<td>'+fmt(s.dd)+'</td><td>'+pct(s.dd_pct)+'</td><td>'+s.lots_avg.toFixed(1)+'</td></tr>';
  });

  const rb=document.querySelector("#table-rounds tbody");
  DATA.runs.v2.rows.forEach(function(r,i){
    rb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+r.entry+'</td><td>'+r.exit+'</td>'+
      '<td>'+fmt(r.cap_before)+'</td><td>'+r.lots+'</td><td>'+fmt(r.margin)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td><td>'+fmt(r.cap_after)+'</td>'+
      '<td class="'+(r.ret>=0?"pos":"neg")+'">'+pct(r.ret)+'</td></tr>';
  });
  document.getElementById("n-rounds").textContent=DATA.runs.v2.rows.length;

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


def main():
    d = json.load(open(os.path.join(OUT, "capital_sim.json"), encoding="utf-8"))
    v2, v2p = d["variants"]["v2"], d["variants"]["v2p"]

    sens_labels = {
        "v2": "① 50% 资金做保证金（本页主口径）",
        "v2_fee2": "② 同①，但计 2 元/张/边手续费",
        "v2_full": "③ 100% 资金做保证金",
        "v2_fixed": "④ 固定 1 手（不复利）",
        "v2_fixed_fee2": "⑤ 固定 1 手 + 2 元/张/边",
    }
    sens = []
    for key in ("v2", "v2_fee2", "v2_full", "v2_fixed", "v2_fixed_fee2"):
        s = d["variants"][key]["stats"]
        sens.append({"label": sens_labels[key], "final": s["final"], "ret": s["total_return"],
                     "cagr": s["cagr"], "dd": s["max_dd"], "dd_pct": s["max_dd_pct"],
                     "lots_avg": s["lots_avg"]})

    payload = {
        "meta": d["meta"],
        "colors": ["#1f6f8b", "#b45309"],
        "equity": {
            "labels": [p[0] for p in v2["equity"]],
            "v2": v2["equity"],
            "v2p": v2p["equity"],
        },
        "runs": {
            "v2": {**v2["stats"], "rows": v2["rows"]},
            "v2p": v2p["stats"],
        },
        "sens": sens,
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "capital_report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
