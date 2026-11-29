# -*- coding: utf-8 -*-
"""Render PB<1.1 + 高仓位 sweep."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PB&lt;1.1 闸门 · 仓位 50%~90%</title>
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
  .legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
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
  <h1>PB &lt; 1.1 闸门 · 仓位 50% ~ 90%</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、五档仓位<span class="hint">30 万本金，无手数上限，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">年化按 2015-03 ~ 2026-11 的 11.74 年计算（含大量空仓期）</caption>
    <thead><tr><th scope="col">保证金占用</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th><th scope="col">年化/回撤</th>
      <th scope="col">最大手数</th><th scope="col">最差单轮</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend" id="legend"></div>
  <svg id="chart" role="img" aria-label="五档仓位的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、PB&lt;1.1 放行的全部 7 轮</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-rounds">
    <caption id="t2">以 90% 仓位为例：手数 = ⌊90% × 资金 ÷ 1,000⌋</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">手数</th><th scope="col">单组盈亏</th><th scope="col">盈亏</th><th scope="col">收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论与风险</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/pb11_sweep.py ·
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
    el("path",{d:dpath,fill:"none",stroke:s.color,"stroke-width":1.6,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  const R=DATA.results;
  document.getElementById("sub").textContent =
    "闸门改为 PB 绝对值 < 1.1（比 1.2 更严），仓位从 50% 拉到 90%，不设最大开仓张数；30 万本金";

  document.getElementById("banner").innerHTML =
    "<b>先说结论：这一档是「低频重仓」打法，但样本太薄。</b>PB<1.1 在 11.7 年里只放行 7 轮，而且 <b>7 轮全胜</b>——" +
    "90% 仓位下年化 16.3%、最大回撤 22.3%，看着很漂亮，但这是 7 次「抄底成功」的样本，撑不起收益预期。" +
    "另外 90% 仓位意味着单轮打满会亏掉约 68% 的资金，这个尾部风险回测里根本没出现过。";

  const tb=document.querySelector("#table-main tbody");
  DATA.order.forEach(function(k){
    const v=R[k];
    const tr=document.createElement("tr");
    if(k==="90") tr.className="key";
    tr.innerHTML='<th scope="row">'+k+'%</th><td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td>'+
      '<td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>'+
      '<td>'+(v.cagr/v.ddp).toFixed(2)+'</td><td>'+v.max_lots+'</td>'+
      '<td class="'+(v.worst>=0?"pos":"neg")+'">'+fmt(v.worst)+'</td>';
    tb.appendChild(tr);
  });

  const lg=document.getElementById("legend");
  DATA.order.forEach(function(k){
    const sp=document.createElement("span");
    sp.innerHTML='<i style="background:'+DATA.colors[k]+'"></i>保证金 '+k+"%";
    lg.appendChild(sp);
  });
  chart(document.getElementById("chart"),
    DATA.order.map(k=>({color:DATA.colors[k], points:DATA.eq[k]})));
  document.getElementById("cap").textContent =
    "五条线在 2024 年后才明显分开——因为 PB<1.1 的 7 次机会有 6 次发生在 2019-2024 年；前面的空仓期资金原地不动。";

  const rb=document.querySelector("#table-rounds tbody");
  R["90"].rows.forEach(function(r,i){
    rb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+r.entry+'</td><td>'+r.exit+'</td>'+
      '<td>'+r.lots+'</td><td>'+fmt(r.pnl/r.lots)+'</td>'+
      '<td class="pos">'+fmt(r.pnl)+'</td><td class="pos">'+pct(r.ret,2)+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>收益随仓位线性放大。</b>50% → 90%，期末 84.6 万 → 176.1 万，年化 9.2% → 16.3%，回撤 13.2% → 22.3%；年化/回撤稳定在 0.70~0.73，加杠杆不改变效率。</li>'+
    '<li><b>7 轮全胜是最大的问题。</b>PB<1.1 只在 2019-01、2020-04~06、2022-11、2024-01~02 这些"极端便宜"的时刻放行，事后看每次都是阶段底部。这不是策略稳健，是样本偏差。</li>'+
    '<li><b>尾部风险被隐藏了。</b>每个周期最差可亏 0.1 元宽度 × 仓位：90% 仓位下单轮最多亏掉约 68% 资金，50% 仓位约 37%。回测里 7 轮都没触发，但实盘不能不防。</li>'+
    '<li><b>流动性不是问题。</b>90% 仓位下最大手数 1,290（每条腿 1,290 张），按 2024 年后的成交量完全能承接。</li>'+
    '<li><b>和现有 plan_pb60 比：</b>年化 16.3% vs 34.6%，回撤 22.3% vs 42.9%。这档是"更稳但更慢"，而且耐心要求极高——2015-2019 整整四年没有一次机会。</li>'+
    '<li><b>建议：</b>不要把它当主策略。如果要压这一注，仓位不超过 50%（单轮最坏 −37%），并且只在 PB<1.1 这种极端估值时才用。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "pb11_sweep.json"), encoding="utf-8"))
    eq = json.load(open(os.path.join(OUT, "pb11_sweep_eq.json"), encoding="utf-8"))
    order = ["50", "60", "70", "80", "90"]
    colors = {"50": "#64748b", "60": "#2e7d32", "70": "#1f6f8b", "80": "#b45309", "90": "#b91c1c"}
    payload = {"results": d, "order": order, "colors": colors,
               "eq": {k: eq[k] for k in order}}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "pb11_sweep.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
