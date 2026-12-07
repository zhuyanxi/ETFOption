# -*- coding: utf-8 -*-
"""最终报告: 50% 保证金 + 连续持仓 + 30% 冷却一轮."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>最终方案 · 连续持仓 + 30% 冷却 · 50% 保证金</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 72px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1200px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(22px,3.2vw,32px);margin:0 0 6px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:15px 18px;margin-top:18px}
  ul.kpis{list-style:none;margin:18px 0 0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(158px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .table-wrapper{overflow:auto;max-inline-size:100%;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  .no-cap{max-block-size:none}
  .scroll{max-block-size:660px}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  tbody tr.tot td,tbody tr.tot th{font-weight:650;background:color-mix(in srgb, var(--acc) 7%, var(--panel))}
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px}
  .note h3{font-size:15px;margin:16px 0 6px}
  .note h3:first-child{margin-top:0}
  .note ol,.note ul{margin:6px 0 0;padding-left:20px}
  .note li{margin:6px 0}
  .warn{border-left:4px solid #c62828}
  @container (width < 620px){
    table,thead,tbody,tr,th,td{display:block}
    thead{display:none}
    caption{display:block;padding:10px 12px 6px}
    tbody tr{padding:8px 12px 10px;border-bottom:1px solid var(--line)}
    tbody td,tbody th{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;
      white-space:normal;text-align:right;background:none;position:static}
    tbody td::before,tbody th::before{content:var(--label,"");color:var(--ink-2);font-size:12px}
  }
  footer{margin-top:38px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>最终方案 · 连续持仓 + 30% 冷却 · 50% 保证金</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<ul class="kpis" id="kpis"></ul>

<h2>一、资金曲线<span class="hint">30 万 → 2,368 万，2015-03 ~ 2026-11</span></h2>
<figure>
  <div class="legend"><span><i style="background:#b45309"></i>账户权益（逐日盯市）</span></div>
  <svg id="chart" role="img" aria-label="资金曲线" viewBox="0 0 1000 420"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>二、每轮持仓明细<span class="hint">86 轮，全部列出</span></h2>
<div class="table-wrapper scroll" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-rounds">
    <caption id="t1">开仓日 → 平仓日（到期前第 6 个交易日）；单组盈亏 = 权利金 − 平仓成本 − 10 元手续费</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">到期月</th>
      <th scope="col">行权价</th><th scope="col">组数</th><th scope="col">权利金/宽度</th><th scope="col">PB分位</th>
      <th scope="col">标的开</th><th scope="col">标的平</th>
      <th scope="col">单组盈亏</th><th scope="col">盈亏</th><th scope="col">开仓资金</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>三、冷却触发记录<span class="hint">权益回撤超 30% 时跳过下一次开仓</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-brake">
    <caption id="t2">每次触发 = "刚亏完就要立刻再开仓"被拦下来，空仓到下个到期日</caption>
    <thead><tr><th scope="col">#</th><th scope="col">触发日</th><th scope="col">当时回撤</th><th scope="col">当时资金</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、逐年盈亏<span class="hint">11 个年度，9 年盈利</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-year">
    <thead><tr><th scope="col">年份</th><th scope="col">盈亏(万元)</th><th scope="col">轮数</th>
      <th scope="col">当年胜率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、月度收益统计<span class="hint">98 个月</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t4" tabindex="0">
  <table id="table-month">
    <thead><tr><th scope="col">指标</th><th scope="col">数值</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>六、最好与最差的 5 轮</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t5" tabindex="0">
  <table id="table-extreme">
    <caption id="t5">单轮最大亏损 −225 万，发生在 2024-08-28（占当时资金的 30%）；最大盈利 +289 万（2026-11-17）</caption>
    <thead><tr><th scope="col">类型</th><th scope="col">开仓日</th><th scope="col">组数</th>
      <th scope="col">单组盈亏</th><th scope="col">盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>七、结论</h2>
<div class="note" id="conclusions"></div>

<h2>八、交割单</h2>
<div class="note">
  <ul>
    <li><a href="brake_statement.xlsx">brake_statement.xlsx</a>：成交明细 86 笔 + 逐轮汇总 + 刹车记录 + 说明（本方案）</li>
    <li><a href="brake_statement.csv">brake_statement.csv</a></li>
    <li>原始数据：<a href="combo.json">combo.json</a>（f50 键）、<a href="final_50.json">final_50.json</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/combo_run.py、brake_statement.py、render_final50.py ·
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
const ord = d => Date.parse(d+"T00:00:00Z")/86400000;
function logTicks(min,max){
  const out=[];
  for(let e=Math.floor(Math.log10(min)); e<=Math.ceil(Math.log10(max)); e++){
    [1,2,3,5].forEach(function(m){
      const v=m*Math.pow(10,e);
      if(v>=min*0.95 && v<=max*1.05) out.push(v);
    });
  }
  return out;
}
function chart(svg){
  const W=1000,H=420,m={l:84,r:74,t:18,b:34};
  const pts=DATA.eq;
  svg.innerHTML="";
  const minV=Math.min.apply(null,pts.map(p=>p[1])), maxV=Math.max.apply(null,pts.map(p=>p[1]));
  const lo=Math.log10(minV*0.9), hi=Math.log10(maxV*1.06);
  const t0=ord(pts[0][0]), t1=ord(pts[pts.length-1][0]);
  const y=v=>H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  logTicks(minV,maxV).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const years=Math.round((t1-t0)/365.25);
  for(let i=0;i<=years;i++){
    const y0=Math.floor(new Date(t0*86400000).getUTCFullYear())+i;
    const d=y0+"-01-01";
    if(ord(d)<t0||ord(d)>t1)continue;
    const tx=el("text",{x:x(d),y:H-m.b+16,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=y0;
  }
  // 最大回撤区间
  if(DATA.dd_peak_day && DATA.dd_day){
    el("rect",{x:x(DATA.dd_peak_day),y:m.t,width:Math.max(1,x(DATA.dd_day)-x(DATA.dd_peak_day)),
      height:H-m.t-m.b,fill:"#c62828","fill-opacity":0.07},svg);
    const tx=el("text",{x:x(DATA.dd_day),y:m.t+14,"font-size":11,"text-anchor":"end",
      fill:"#c62828","fill-opacity":0.8},svg);
    tx.textContent="最大回撤 −"+pct(DATA.ddp);
  }
  const dpath=pts.map((p,j)=>(j?"L":"M")+x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
  el("path",{d:dpath,fill:"none",stroke:"#b45309","stroke-width":1.7,"stroke-linejoin":"round"},svg);
  // 终值标注
  const last=pts[pts.length-1];
  el("circle",{cx:x(last[0]),cy:y(last[1]),r:3.2,fill:"#b45309"},svg);
  const lab=el("text",{x:W-m.r+6,y:y(last[1])+4,"font-size":11,fill:"currentColor","fill-opacity":0.7},svg);
  lab.textContent=fmt(last[1]);
}
function render(){
  const D=DATA;
  document.getElementById("sub").textContent =
    "闸门：PB 5 年分位 < 60% 且 权利金/宽度 ≥ 30% ｜ 平仓即开仓 ｜ 权益回撤 > 30% 空仓一轮 ｜ 保证金 50%、无手数上限 ｜ 30 万本金、2.5 元/张/边";

  document.getElementById("banner").innerHTML =
    "<b>30 万 → "+fmt(D.final)+" 元，年化 "+pct(D.cagr)+"，最大回撤 "+pct(D.ddp)+"。</b>"+
    "86 轮、胜率 "+pct(D.win)+"，最大手数 "+D.max_lots+" 组。"+
    "回撤发生在 2024-05-22 → 2024-09-13（"+pct(D.ddp)+" / "+fmt(D.dd)+" 元），这个幅度在你的 80% 预算之内。";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(D.final), "总收益 "+pct(D.final/300000-1)],
    ["年化", pct(D.cagr), "11.74 年"],
    ["最大回撤", pct(D.ddp), fmt(D.dd)+" 元"],
    ["轮数 / 胜率", D.rounds+" / "+pct(D.win), D.win_n+" 胜"],
    ["单组均值 / 中位", D.per_mean.toFixed(1)+" / "+D.per_median.toFixed(1), "元/组"],
    ["最大手数", D.max_lots, "每条腿 "+D.max_lots+" 张"],
    ["持仓时间", fmt(D.hold_days)+" 天", "平均 "+D.avg_hold.toFixed(0)+" 天/轮"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  chart(document.getElementById("chart"));
  document.getElementById("cap").textContent =
    "红色区域是 2024-05-22 到 2024-09-13 的最大回撤段：从 1,024 万跌到 536 万（−59.1%），随后在 2025-2026 年涨回并翻了 4 倍多。";

  const rb=document.querySelector("#table-rounds tbody");
  D.rounds_data.forEach(function(r){
    rb.innerHTML+='<tr><th scope="row">'+r.i+'</th><td>'+r.in+'</td><td>'+r.out+'</td><td>'+r.exp+'</td>'+
      '<td>'+r.k1.toFixed(3)+' / '+r.k2.toFixed(3)+'</td><td>'+r.lots+'</td><td>'+pct(r.ratio)+'</td>'+
      '<td>'+r.pb+'%</td><td>'+r.s_in.toFixed(3)+'</td><td>'+r.s_out.toFixed(3)+'</td>'+
      '<td class="'+(r.per>=0?"pos":"neg")+'">'+r.per.toFixed(1)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td><td>'+fmt(r.cap)+'</td></tr>';
  });

  const bb=document.querySelector("#table-brake tbody");
  D.brakes.forEach(function(b,i){
    bb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+b.date+'</td><td>'+pct(b.dd)+'</td><td>'+fmt(b.cap)+'</td></tr>';
  });

  const yb=document.querySelector("#table-year tbody");
  D.yearly.forEach(function(y){
    yb.innerHTML+='<tr><th scope="row">'+y.year+'</th>'+
      '<td class="'+(y.pnl>=0?"pos":"neg")+'">'+fmt(y.pnl/10000)+'</td><td>'+y.n+'</td><td>'+pct(y.win)+'</td></tr>';
  });
  const sumPnl=D.yearly.reduce((a,b)=>a+b.pnl,0), sumN=D.yearly.reduce((a,b)=>a+b.n,0);
  yb.innerHTML+='<tr class="tot"><th scope="row">合计</th><td>'+fmt(sumPnl/10000)+'</td><td>'+sumN+'</td><td>'+pct(D.win)+'</td></tr>';

  const mb=document.querySelector("#table-month tbody");
  [["月均收益", pct(D.monthly_mean,2)],
   ["月度波动（标准差）", pct(D.monthly_std,2)],
   ["上涨月占比", pct(D.monthly_pos)+"（"+Math.round(D.monthly_pos*D.mrets.length)+" / "+D.mrets.length+"）"],
   ["最好月份", pct(Math.max.apply(null,D.mrets.map(r=>r[1])),2)+"（"+D.mrets.reduce((a,b)=>b[1]>a[1]?b:a)[0]+"）"],
   ["最差月份", pct(Math.min.apply(null,D.mrets.map(r=>r[1])),2)+"（"+D.mrets.reduce((a,b)=>b[1]<a[1]?b:a)[0]+"）"],
   ["年化 / 回撤", (D.cagr/D.ddp).toFixed(2)]].forEach(function(r){
    mb.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td>'+r[1]+'</td></tr>';
  });

  const eb=document.querySelector("#table-extreme tbody");
  D.best.forEach(function(t){
    eb.innerHTML+='<tr><th scope="row">最好</th><td>'+t.d+'</td><td>'+t.lots+'</td>'+
      '<td class="pos">'+t.per.toFixed(1)+'</td><td class="pos">'+fmt(t.pnl)+'</td></tr>';
  });
  D.worst.forEach(function(t){
    eb.innerHTML+='<tr><th scope="row">最差</th><td>'+t.d+'</td><td>'+t.lots+'</td>'+
      '<td class="neg">'+t.per.toFixed(1)+'</td><td class="neg">'+fmt(t.pnl)+'</td></tr>';
  });

  document.getElementById("conclusions").innerHTML =
    '<h3>一、这套方案靠什么赚钱</h3>'+
    '<p>三点叠加：<b>估值闸门</b>（PB 5 年分位 &lt; 60% 才卖，避开贵的时候）、<b>权利金过滤</b>（≥ 宽度 30%，不在薄利时卖）、<b>连续持仓</b>（平仓即开仓，把空窗期也吃满 theta）。'+
    '86 轮里 63 轮盈利，单组中位数 +227 元，均值 +126 元——均值低于中位数，说明是"赢多输大"的典型卖方结构。</p>'+
    '<h3>二、最大的风险是什么</h3>'+
    '<p><b>单轮尾部风险。</b>最差一轮 −225 万（2024-08-28，占当时资金 30%）。50% 保证金下，一个周期最坏可以亏掉约 60% 资金。'+
    '回测里最大回撤 59.1%，发生在 2024-05-22 → 2024-09-13，账面从 1,024 万跌到 536 万。<b>这个幅度在 80% 预算内，但持仓时要做好心理准备。</b></p>'+
    '<h3>三、冷却规则的实际作用</h3>'+
    '<p>触发 5 次（2016-01-19、2018-07-17、2019-05-14、2020-03-17、2024-09-13），每次拦下"刚亏完就立刻再开仓"的动作。'+
    '它把期末资金从 1,666 万抬到 2,368 万（+42%），<b>但不降低最大回撤</b>——回撤在持仓内部形成，开仓时点的刹车管不到。它的价值是"避开最差的一次接刀"，不是"控制回撤"。</p>'+
    '<h3>四、8 个必须知道的数字</h3>'+
    '<ol>'+
    '<li><b>最大手数 '+D.max_lots+' 组</b>（每条腿 '+D.max_lots+' 张）：2026 年 ATM 合约日成交几万张，占比约 10%~20%，实盘必须分 3~5 批下单。</li>'+
    '<li><b>胜率 '+pct(D.win)+'</b>：86 轮赢 63 轮，但亏损轮平均单组 −'+D.per_loss.toFixed(0)+' 元，是盈利轮（+'+D.per_win.toFixed(0)+' 元）的 '+Math.abs(D.per_loss/D.per_win).toFixed(1)+' 倍。</li>'+
    '<li><b>月度波动 '+pct(D.monthly_std,2)+'</b>：单月最大回撤可能超过 20%，这是卖方策略的常态。</li>'+
    '<li><b>持仓时间覆盖 '+pct(D.hold_days/2857)+'</b>（2,365 / 2,857 个交易日）：大部分时间在场，只有闸门关闭或冷却时才空仓。</li>'+
    '<li><b>年化 45.1% 里，2025-2026 两年贡献了大头</b>（占累计盈利的大半），对最近两年行情依赖很重。</li>'+
    '<li><b>2020 年只赚了 19 万</b>：那一年波动大但方向反复，卖方左右挨打——策略不适应震荡年。</li>'+
    '<li><b>2018 年亏 108 万</b>：单边下跌年，闸门没能完全避开（PB 便宜但继续跌）。</li>'+
    '<li><b>最大回撤段持续 3.7 个月</b>（2024-05-22 → 2024-09-13，共 114 天），账面从 1,024 万跌到 536 万。</li>'+
    '</ol>'+
    '<h3>五、执行建议</h3>'+
    '<ul>'+
    '<li><b>起点</b>：30 万不够分散手数风险，建议 100 万以上起步（单轮最坏 30 万 = 30%）；</li>'+
    '<li><b>分批</b>：单次下单不超过合约日成交量的 10%，'+D.max_lots+' 组分 3~5 批；</li>'+
    '<li><b>止损纪律</b>：不要用"权利金亏损比例"止损（会误触），用"标的价格距离"（close−low &gt; 0.10 元）判断；</li>'+
    '<li><b>冷却</b>：回撤超 30% 强制空仓一个月，这条照做——它至少能防止情绪化补仓；</li>'+
    '<li><b>月度更新</b>：每月末更新 PB 数据、重算分位，再决定下个月开不开仓。</li>'+
    '</ul>'+
    '<h3>六、这份回测的局限</h3>'+
    '<p>按收盘价成交、只计 2.5 元/张手续费、<b>未计滑点与冲击成本</b>；期权数据来自第三方免费源；86 轮样本对"连续持仓"这个改动来说仍然偏少；'+
    '2025-2026 的行情（低波慢涨）是卖方最舒服的环境，未来未必重现。<b>结论仅供研究，不构成投资建议。</b></p>';
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "final_50.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "final_50.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
