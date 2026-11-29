# -*- coding: utf-8 -*-
"""Render the reverse-repo overlay report."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>dd80 + 国债逆回购：空仓期不再空转</title>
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
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:14px 18px;margin-top:18px}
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
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
  @container (width < 620px){
    table,thead,tbody,tr,th,td{display:block}
    thead{display:none}
    caption{display:block;padding:10px 12px 6px}
    tbody tr{padding:8px 12px 10px;border-bottom:1px solid var(--line)}
    tbody td,tbody th{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;
      white-space:normal;text-align:right;background:none;position:static}
    tbody td::before,tbody th::before{content:var(--label,"");color:var(--ink-2);font-size:12px}
  }
  footer{margin-top:36px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>dd80 + 国债逆回购 · 空仓期不再空转</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、七种口径<span class="hint">逆回购年化 1.5% ~ 2.5%</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">"空仓期"只给闸门挡住、没有持仓的月份计息；"全部闲资"连持仓期没被保证金占用的部分也计息</caption>
    <thead><tr><th scope="col">方案</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th><th scope="col">逆回购利息合计</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>不计息（原方案）</span>
                      <span><i style="background:#b45309"></i>空仓期 2.0%</span>
                      <span><i style="background:#2e7d32"></i>全部闲资 2.0%</span></div>
  <svg id="chart" role="img" aria-label="含逆回购的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、钱是怎么来的</h2>
<div class="note">
  <ol>
    <li><b>策略只用掉一半资金。</b>保证金上限 50%，意味着任何时点都有一半左右的资金躺着；闸门挡掉的月份更是 100% 闲置。</li>
    <li><b>闲置资金可以每天做 1 天期逆回购（GC001）。</b>收盘后买入、次日开盘资金可用，年化 1.5%~2.5%，几乎无风险。</li>
    <li><b>复利效应不小。</b>按 2% 计，全周期利息约 56 万元，期末从 638 万变成 708 万（+70 万，年化 29.8% → 30.9%）。</li>
    <li><b>回撤几乎不变。</b>42.9% → 42.6%：利息是单调增加的现金流，不改变风险结构，但让空仓期不再"白等"。</li>
    <li><b>这是"免费的午餐"里最稳妥的一份。</b>不增加杠杆、不增加保证金、不改变开平仓规则，只是把闲置资金从活期搬到逆回购。</li>
  </ol>
</div>

<h2>四、实盘怎么执行</h2>
<div class="note">
  <ol>
    <li><b>标的</b>：上交所 GC001（1 天期），深交所 R-001 亦可；资金量小时两者差别不大。</li>
    <li><b>时点</b>：每个交易日 15:00 前账户里剩下的可用资金，全仓做 1 天期；次日资金自动回到账户，不耽误开仓。</li>
    <li><b>费率</b>：逆回购手续费约成交额的 0.001%（10 万元约 1 元），成本可忽略；利息收入按现行规定不缴个人所得税。</li>
    <li><b>节奏红利</b>：周四、月末、季末、年末的 GC001 利率经常跳到 5% 以上，实际年化会略高于 2% 的假设。</li>
    <li><b>注意</b>：部分券商要求逆回购资金"可用不可取"，不影响第二天开仓；但如果开仓日当天资金已经被占用，需提前一天规划。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 逆回购按年化固定利率估算，逐日计息 ·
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
  const R=DATA.results;
  document.getElementById("sub").textContent =
    "在 dd80 计划（PB<60% 闸门 + 50% 保证金 + 1200 手）上，把闲置资金做国债逆回购；30 万本金，2015-03 ~ 2026-11";

  const base=R["基准(不计息)"], best=R["全部闲资 2.0%"];
  document.getElementById("banner").innerHTML =
    "<b>结论：白捡的收益，建议加上。</b>按年化 2%、全部闲置资金计息，期末从 "+fmt(base.final)+
    " 元变成 <b>"+fmt(best.final)+" 元</b>（+70 万），年化 29.8% → <b>30.9%</b>，最大回撤反而略降到 "+
    pct(best.ddp)+"。不改变任何交易规则，只是把空转的资金放进逆回购。";

  const tb=document.querySelector("#table-main tbody");
  DATA.order.forEach(function(name){
    const v=R[name];
    const tr=document.createElement("tr");
    if(name==="全部闲资 2.0%") tr.className="key";
    tr.innerHTML='<th scope="row">'+name+'</th><td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td>'+
      '<td>'+pct(v.ddp)+'</td><td>'+fmt(v.interest)+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b45309", points:DATA.eq_idle},
    {color:"#2e7d32", points:DATA.eq_all},
  ]);
  document.getElementById("cap").textContent =
    "三条线在持仓期基本重合，差异全部来自空仓月份和闲置资金的利息；绿线（全部闲资）在 2019 年后拉开明显距离。";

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
    res = json.load(open(os.path.join(OUT, "repo.json"), encoding="utf-8"))
    eq = json.load(open(os.path.join(OUT, "repo_equity.json"), encoding="utf-8"))
    order = ["基准(不计息)", "空仓期 1.5%", "空仓期 2.0%", "空仓期 2.5%",
             "全部闲资 1.5%", "全部闲资 2.0%", "全部闲资 2.5%"]
    payload = {"results": res, "order": order,
               "eq_base": eq["基准(不计息)"], "eq_idle": eq["空仓期 2.0%"], "eq_all": eq["全部闲资 2.0%"]}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "repo_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
