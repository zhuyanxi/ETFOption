# -*- coding: utf-8 -*-
"""Render the 80%-drawdown-budget plan."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>80% 回撤预算下的方案</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  .table-wrapper{overflow:auto;max-inline-size:100%;container-type:inline-size;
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
  tbody tr.key td,tbody tr.key th{background:color-mix(in srgb, var(--acc) 8%, var(--panel));font-weight:600}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
  .hi{border-left:4px solid var(--acc)}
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
  <h1>80% 回撤预算 · 仓位方案</h1>
  <p class="sub" id="sub"></p>
</header>

<h2>推荐方案<span class="hint">PB&lt;60% 闸门 + 50% 保证金 + 1200 手上限</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>仓位与手数上限的完整扫描<span class="hint">全部含 2.5 元/张/边手续费，30 万本金</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t-h" tabindex="0">
  <table id="table-main">
    <caption id="t-h">同一策略只改两个旋钮：保证金占用比例、单手数上限；红底为推荐档</caption>
    <thead><tr><th scope="col">保证金</th><th scope="col">手数上限</th><th scope="col">期末资金</th>
      <th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th>
      <th scope="col">年化/回撤</th><th scope="col">最差单轮</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>资金曲线<span class="hint">对数坐标，三条线对应三档仓位</span></h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>30% 保证金 / 200 手（旧计划）</span>
                      <span><i style="background:#2e7d32"></i>40% / 1200 手</span>
                      <span><i style="background:#b45309"></i>50% / 1200 手（推荐）</span></div>
  <svg id="chart" role="img" aria-label="三档仓位的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>为什么不把 80% 用满</h2>
<div class="note hi">
  <ol>
    <li><b>边际收益递减明显。</b>50% → 60%：年化 29.8% → 30.8%（+1.0pp），回撤 42.9% → 49.7%（+6.8pp）；60% → 70%：年化 30.8% → 31.7%（+0.9pp），回撤 49.7% → 56.0%（+6.3pp）。每多冒 6 个点的回撤，只换 1 个点的年化。</li>
    <li><b>手数上限比仓位更影响结果。</b>同样 50% 仓位，手数上限从 400 提到 1200：年化 22.4% → 29.8%，回撤 39.6% → 42.9%。因为限制手数等于让后段的复利空转。</li>
    <li><b>80% 的预算要留给“历史没出现过”的行情。</b>回测里的 42.9% 是历史最差；真实市场可能更糟。50% 仓位留下 37 个点的缓冲，比 70% 仓位（只剩 24 个点）安全得多。</li>
    <li><b>单轮风险仍然是 38%。</b>50% 保证金下，一轮打满亏损 = 0.1 元宽度 × 50% 仓位 ≈ 资金的 38%；历史上最差一轮 −28.5%。这是“一次就可能发生”的风险，不是尾部。</li>
    <li><b>流动性边界。</b>1200 手 = 每条腿 1200 张。2021 年以后 ATM 合约日成交在数万张量级，占比 2%~5%，还能接受；再往上（2000+ 手）就要分批建仓，滑点会明显吃掉收益。</li>
  </ol>
</div>

<h2>三档对比</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2-h" tabindex="0">
  <table id="table-three">
    <caption id="t2-h">同样的策略和闸门，只改仓位</caption>
    <thead><tr><th scope="col">方案</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th><th scope="col">最差单轮</th><th scope="col">适合谁</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 策略 V2+（权利金 ≥ 宽度 30%）+ PB&lt;60% 闸门 ·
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
function chart(svg, series){
  const W=960,H=400,m={l:80,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(s=>s.points.forEach(p=>all.push(p[1])));
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.9), hi=Math.log10(maxV*1.06);
  const t0=ord(series[0].points[0][0]), t1=ord(series[0].points[series[0].points.length-1][0]);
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
  series.forEach(function(s){
    const dpath=s.points.map((p,j)=>(j?"L":"M")+x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
    el("path",{d:dpath,fill:"none",stroke:s.color,"stroke-width":1.7,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  const R=DATA.rec, M=DATA.mid, B=DATA.base;
  document.getElementById("sub").textContent =
    "30 万本金 · V2+ 认沽价差 + PB<60% 闸门 · 70 轮 · 2015-03 ~ 2026-11 · 2.5 元/张/边";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(R.final)+" 元", "总收益 "+pct(R.final/300000-1)],
    ["年化", pct(R.cagr), R.years.toFixed(1)+" 年（含空仓期）"],
    ["最大回撤", pct(R.ddp), fmt(R.dd)+" 元"],
    ["回撤预算占用", pct(R.ddp/0.8), "80% 预算里用了 " + pct(R.ddp/0.8,0)],
    ["最差单轮", pct(R.worst), "约 "+fmt(Math.abs(R.worst)*300000)+" 元（按 30 万计）"],
    ["最大手数", R.max_lots, "每条腿 1200 张"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#table-main tbody");
  DATA.table.forEach(function(r){
    const tr=document.createElement("tr");
    if(r.frac===0.5 && r.cap===1200) tr.className="key";
    tr.innerHTML='<th scope="row">'+Math.round(r.frac*100)+'%</th><td>'+r.cap+'</td>'+
      '<td>'+fmt(r.final)+'</td><td>'+pct(r.cagr)+'</td><td>'+pct(r.ddp)+'</td>'+
      '<td>'+fmt(r.dd)+'</td><td>'+(r.cagr/r.ddp).toFixed(2)+'</td>'+
      '<td class="neg">'+pct(r.worst)+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.base_eq},
    {color:"#2e7d32", points:DATA.mid_eq},
    {color:"#b45309", points:DATA.rec_eq},
  ]);
  document.getElementById("cap").textContent =
    "灰线是现在的计划（16.2% / 27.5%），橙线是推荐档（29.8% / 42.9%）；两条橙绿线在 2020 年后分叉明显。";

  const tb2=document.querySelector("#table-three tbody");
  [["30% / 200 手（旧）", B, "保守，回撤最小"],
   ["40% / 1200 手", M, "平衡，回撤 35.5%"],
   ["50% / 1200 手（推荐）", R, "用掉一半多的回撤预算"]].forEach(function(row){
    const v=row[1];
    tb2.innerHTML+='<tr><th scope="row">'+row[0]+'</th><td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td>'+
      '<td>'+pct(v.ddp)+'</td><td>'+pct(v.worst)+'</td><td style="text-align:left">'+row[2]+'</td></tr>';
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


def main():
    d = json.load(open(os.path.join(OUT, "dd80.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "dd80_plan.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
