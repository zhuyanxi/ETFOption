# -*- coding: utf-8 -*-
"""Render the PB<60% execution plan."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>执行计划：V2+ 认沽价差 + PB&lt;60% 估值闸门</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--pb:#2563eb;--band:#f59e0b;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868;--pb:#7fb0ff;--band:#fbbf24;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .rules{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));margin-top:18px}
  .rules div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .rules b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  .rules strong{font-size:18px;font-variant-numeric:tabular-nums}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:14px 18px;margin-top:18px}
  .banner b{color:var(--acc)}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  .legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:6px;vertical-align:2px}
  .legend i.band{height:10px;vertical-align:-2px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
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
  .plan{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px}
  .plan ol{margin:6px 0 0;padding-left:20px}
  .plan li{margin:8px 0}
  .warn{border-left:4px solid var(--up)}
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
  <h1>执行计划 · V2+ 认沽价差 + PB&lt;60% 估值闸门</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="rules">
  <div><b>策略</b><span>卖 ATM 认沽 + 买低 0.1 元认沽，各 1 张/组</span></div>
  <div><b>节奏</b><span>到期日收盘开仓 → 到期前 6 个交易日平仓</span></div>
  <div><b>闸门</b><span>开仓日上证50 PB 处于近 5 年 60% 分位以下</span></div>
  <div><b>仓位</b><span>保证金 ≤ 50% 资金，无组数上限</span></div>
</div>

<div class="banner" id="banner"></div>

<h2>一、回测结果<span class="hint">2015-03 ~ 2026-11，含 2.5 元/张/边手续费</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>资金曲线 + PB 分位<span class="hint">左轴资金（对数），右轴 PB 5 年分位</span></h2>
<figure>
  <div class="legend">
    <span><i style="background:var(--acc)"></i>资金曲线</span>
    <span><i style="background:var(--pb)"></i>上证50 PB 5 年分位（右轴）</span>
    <span><i class="band" style="background:color-mix(in srgb, var(--band) 30%, transparent);border:1px solid var(--band)"></i>闸门关闭区间（PB 分位 ≥ 60%，策略空仓）</span>
  </div>
  <svg id="chart-eq" role="img" aria-label="计划资金曲线与 PB 分位" viewBox="0 0 960 380"></svg>
  <figcaption id="cap-eq"></figcaption>
</figure>

<h2>回撤<span class="hint">相对历史最高资金</span></h2>
<figure>
  <svg id="chart-dd" role="img" aria-label="资金回撤" viewBox="0 0 960 240"></svg>
  <figcaption id="cap-dd"></figcaption>
</figure>

<h2>逐年表现</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="y-h" tabindex="0">
  <table id="table-year">
    <caption id="y-h">每年的轮数、盈亏与年末资金</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">轮数</th><th scope="col">当年盈亏</th>
      <th scope="col">平均手数</th><th scope="col">最大手数</th><th scope="col">年末资金</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、逐轮明细<span class="hint">共 <span id="n-rounds"></span> 轮</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="r-h" tabindex="0">
  <table id="table-rounds">
    <caption id="r-h">开仓日的 PB 分位、行权价、手数与盈亏</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓</th><th scope="col">平仓</th>
      <th scope="col">PB 分位</th><th scope="col">行权价</th><th scope="col">手数</th>
      <th scope="col">保证金</th><th scope="col">权利金</th><th scope="col">盈亏</th>
      <th scope="col">平仓后资金</th><th scope="col">收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>三、执行清单</h2>
<div class="plan">
  <ol>
    <li><b>每月到期日</b>（第四个星期三，遇节假日顺延）收盘前 10 分钟，查一次上证50 的 PB 5 年分位（月频，取上月末值即可）。</li>
    <li><b>分位 ≥ 60%</b>：本月空仓，不挂单、不动仓位，等下一个到期日。</li>
    <li><b>分位 &lt; 60%</b>：卖出当日最接近标的收盘价的认沽（ATM），同时买入行权价低 0.1 元的那一档认沽；组数 = ⌊50% × 资金 ÷ 1,000⌋（不设上限）。</li>
    <li><b>开仓后</b>：不盯盘、不加仓；只在合约到期前第 6 个交易日收盘平仓。</li>
    <li><b>记录</b>：登记开仓日、PB 分位、行权价、手数、权利金、平仓日、盈亏；每季度核对一次净值。</li>
  </ol>
</div>

<h2>四、风险提示</h2>
<div class="plan warn">
  <ol id="risk-list"></ol>
</div>

<footer>
  数据源：510050_options.sqlite（期权日线、自建 IV）+ 乐咕乐股（上证50 PE/PB 月频）·
  手续费 2.5 元/张/边 · 本页为单文件离线报告，无外部依赖。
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
function eqChart(svg, eq, pb){
  const W=960,H=380,m={l:74,r:58,t:18,b:34};
  svg.innerHTML="";
  const vals=eq.map(p=>p[1]);
  const lo=Math.log10(Math.min.apply(null,vals)*0.92), hi=Math.log10(Math.max.apply(null,vals)*1.06);
  const t0=ord(eq[0][0]), t1=ord(eq[eq.length-1][0]);
  const y=v=>H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  const yP=v=>H-m.b-v*(H-m.t-m.b);
  // 闸门关闭(PB 分位>=60%)的区间
  for(let i=0;i<pb.length-1;i++){
    if(pb[i][1] >= 0.6){
      const a=x(pb[i][0]), b=x(pb[i+1][0]);
      el("rect",{x:a,y:m.t,width:Math.max(0,b-a),height:H-m.t-m.b,
        fill:"var(--band)","fill-opacity":0.15},svg);
    }
  }
  // 左轴(资金)网格
  logTicks(Math.min.apply(null,vals),Math.max.apply(null,vals)).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  // 右轴(PB 分位)刻度
  [0,0.25,0.5,0.75,1].forEach(function(v){
    const tx=el("text",{x:W-m.r+8,y:yP(v)+4,"text-anchor":"start","font-size":11,
      fill:"var(--pb)","fill-opacity":0.85},svg);
    tx.textContent=(v*100)+"%";
  });

  // 60% 门槛虚线
  el("line",{x1:m.l,x2:W-m.r,y1:yP(0.6),y2:yP(0.6),stroke:"var(--band)","stroke-width":1.1,
    "stroke-dasharray":"5 4","stroke-opacity":0.9},svg);
  // 年份
  const years=Math.round((t1-t0)/365.25);
  for(let i=0;i<=years;i++){
    const y0=Math.floor(new Date(t0*86400000).getUTCFullYear())+i;
    const d=y0+"-01-01";
    if(ord(d)<t0||ord(d)>t1)continue;
    const tx=el("text",{x:x(d),y:H-m.b+16,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=y0;
  }
  // 资金曲线
  const dpath=eq.map((p,j)=>(j?"L":"M")+x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
  el("path",{d:dpath,fill:"none",stroke:"var(--acc)","stroke-width":1.9,"stroke-linejoin":"round"},svg);
  // PB 分位(阶梯线)
  const pp=pb.map((p,i)=>(i?"L":"M")+x(p[0]).toFixed(1)+","+yP(Math.min(1,Math.max(0,p[1]))).toFixed(1)).join(" ");
  el("path",{d:pp,fill:"none",stroke:"var(--pb)","stroke-width":1.25,"stroke-opacity":0.9},svg);
}
function ddChart(svg, eq){
  const W=960,H=240,m={l:64,r:20,t:16,b:30};
  svg.innerHTML="";
  let peak=eq[0][1], dds=[];
  eq.forEach(function(p){ peak=Math.max(peak,p[1]); dds.push([p[0],(p[1]-peak)/peak*100]); });
  const minV=Math.min.apply(null,dds.map(d=>d[1]));
  const t0=ord(dds[0][0]), t1=ord(dds[dds.length-1][0]);
  const y=v=>m.t+(0-v)/(0-minV||1)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  [0,minV/2,minV].forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.35:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t.toFixed(0)+"%";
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
  const dpath=dds.map((p,j)=>(j?"L":"M")+x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
  el("path",{d:dpath+" L"+x(dds[dds.length-1][0]).toFixed(1)+","+y(0)+" L"+x(dds[0][0]).toFixed(1)+","+y(0)+" Z",
    fill:"var(--down)","fill-opacity":0.15,stroke:"none"},svg);
  el("path",{d:dpath,fill:"none",stroke:"var(--down)","stroke-width":1.4},svg);
}
function render(){
  const C=DATA.current;
  document.getElementById("sub").textContent =
    "30 万本金 · 70 轮 · 2015-03-02 ~ 2026-11-27 · 手续费 2.5 元/张/边 · 已扣除空仓期";

  document.getElementById("banner").innerHTML =
    "<b>当前状态：本月（2026-12-23 开仓日）不开仓。</b>"+
    "上证50 最新 PB = "+C.pb.toFixed(2)+"（"+C.date+"），5 年分位 "+C.pct+"%，高于 60% 门槛（对应 PB "+C.thr.toFixed(2)+
    "）。按规则空仓等待；下一个观察日是 2027-01-27 的到期日，届时再看 12 月末的 PB。"+
    "若届时分位回到 60% 以下，30 万资金按 50% 保证金可开 "+C.lots_now+" 组（占用 15 万元）。";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(DATA.final)+" 元", "总收益 "+pct(DATA.final/DATA.initial-1)],
    ["年化", pct(DATA.cagr), DATA.years+" 年（含空仓期）"],
    ["最大回撤", pct(DATA.ddp), fmt(DATA.dd)+" 元"],
    ["轮数 / 胜率", DATA.rounds.length+" / "+pct(DATA.win), "平均每轮 "+fmt(DATA.avg_pnl)+" 元"],
    ["平均 / 最大手数", DATA.avg_lots.toFixed(0)+" / "+DATA.max_lots, "50% 保证金，无上限"],
    ["最差单轮", fmt(DATA.worst.pnl)+" 元", DATA.worst.entry],
    ["最好单轮", fmt(DATA.best.pnl)+" 元", DATA.best.entry],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  eqChart(document.getElementById("chart-eq"), DATA.equity, DATA.pb_curve);
  document.getElementById("cap-eq").textContent =
    "橙线是资金（左轴，对数），蓝线是上证50 PB 的 5 年滚动分位（右轴），黄色阴影和虚线（60%）是闸门关闭的区间。"+
    "可以看到资金曲线走平、停止增长的段落，几乎都落在阴影里；反过来，2015 下半年、2018 下半年、2022 年这些分位回落的窗口，正好是加仓和赚钱的时段。";

  ddChart(document.getElementById("chart-dd"), DATA.equity);
  document.getElementById("cap-dd").textContent =
    "最大回撤 "+pct(DATA.ddp)+"（"+fmt(DATA.dd)+" 元）；对比不加闸门的 V2+ 是 48.1%。";

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(r){
    yb.innerHTML+='<tr><th scope="row">'+r.year+'</th><td>'+r.rounds+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td>'+
      '<td>'+r.lots_avg.toFixed(1)+'</td><td>'+r.lots_max+'</td><td>'+fmt(r.cap_end)+'</td></tr>';
  });

  const rb=document.querySelector("#table-rounds tbody");
  DATA.rounds.forEach(function(r,i){
    rb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+r.entry+'</td><td>'+r.exit+'</td>'+
      '<td>'+r.pb_pct.toFixed(1)+'%</td><td>'+r.K1.toFixed(3)+" / "+r.K2.toFixed(3)+'</td>'+
      '<td>'+r.lots+'</td><td>'+fmt(r.margin)+'</td><td>'+fmt(r.credit)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td><td>'+fmt(r.cap_after)+'</td>'+
      '<td class="'+(r.ret>=0?"pos":"neg")+'">'+pct(r.ret,2)+'</td></tr>';
  });
  document.getElementById("n-rounds").textContent=DATA.rounds.length;

  const risk=[
    "单轮最大亏损 ≈ 资金的 38%（0.1 元宽度 × 50% 保证金），历史上最差一轮 "+fmt(DATA.worst.pnl)+" 元。",
    "最大回撤 "+pct(DATA.ddp)+"，比不加闸门的 48.1% 好，但仍有 27%——实盘要对这个数字有心理准备。",
    "估值闸门会错过行情：2020-2021 和 2024-2026 的大部分月份 PB 分位都在 60% 以上，账户会长时间空仓。历史年化 16.2% 是在 11.7 年里只有 70 个月持仓的情况下拿到的。",
    "PB 分位用滚动 5 年窗口，极端行情下阈值会漂移（例如 2026 年门槛是 PB 1.24，2018 年只有 1.1 左右），执行时以当月的分位数为准，不要记死数值。",
    "不设组数上限，后期单腿手数会到数千张（历史上最大 "+DATA.max_lots+" 组），要按当时的 ATM 成交量分批下单；滑点按每条腿 0.0005 元估算约再吃掉 1~2 个百分点年化。",
  ];
  const rl=document.getElementById("risk-list");
  risk.forEach(function(t){ rl.innerHTML+='<li>'+t+'</li>'; });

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
    d = json.load(open(os.path.join(OUT, "plan_pb60.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "plan_pb60.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
