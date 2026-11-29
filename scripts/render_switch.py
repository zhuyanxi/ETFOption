# -*- coding: utf-8 -*-
"""Render the put/call switch study."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PB 高位改卖认购价差：回测与结论</title>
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
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--up);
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
  <h1>PB 高位改卖认购价差 · 回测与结论</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、四个版本<span class="hint">30 万本金，50% 保证金 / 1200 手上限，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">同一套开仓节奏，只改“PB 高位时做什么”</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">认购轮数</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th>
      <th scope="col">最大回撤(元)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>仅认沽（PB&lt;60% 才做）</span>
                      <span><i style="background:#b91c1c"></i>PB≥60% 改卖认购</span>
                      <span><i style="background:#b45309"></i>仅 PB≥80% 才卖认购</span></div>
  <svg id="chart" role="img" aria-label="三个版本的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、认购腿的质量<span class="hint">这是问题的根源</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-call">
    <caption id="t2">105 个认购价差轮次的单组盈亏（每轮 1 组）</caption>
    <thead><tr><th scope="col">指标</th><th scope="col">数值</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h3 style="font-size:14px;margin:22px 0 8px;color:var(--ink-2)">最差的 5 轮认购</h3>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-worst">
    <caption id="t3">全部发生在标的上涨的月份</caption>
    <thead><tr><th scope="col">开仓日</th><th scope="col">行权价</th><th scope="col">标的(开→平)</th>
      <th scope="col">单组盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、按年看<span class="hint">PB≥60% 改卖认购的版本</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t4" tabindex="0">
  <table id="table-year">
    <caption id="t4">认购轮次集中在 2017、2018、2020、2021、2022；2024-2026 大部分月份 PB 分位在 60% 以上</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">总盈亏</th><th scope="col">轮数</th>
      <th scope="col">其中认购</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、结论</h2>
<div class="note">
  <ol>
    <li><b>认购价差整体是负期望。</b>105 轮累计 −2,570 元/组，平均 −24.5 元/轮，胜率 49.5%，权利金均值 372 元、平仓成本均值 386 元——收的和付的一样多，费用全是亏的。原因是上证50 这 11 年整体上行，卖认购等于逆着趋势收小钱。</li>
    <li><b>把 PB≥60% 的月份改成卖认购，收益几乎没变、回撤翻倍。</b>年化 30.0% → 30.1%，最大回撤 42.9% → 62.9%（金额 80 万 → 162 万）。也就是说，估值闸门省下来的风险，又被认购腿原样加了回去。</li>
    <li><b>只看 PB≥80% 的极端高估才卖认购，结果好看一些，但不可靠。</b>年化 31.9%、回撤 42.9%（84 轮里 14 轮认购）。可门槛 70% 时年化只有 25.2%、门槛 75% 时 31.6%——不单调，说明这 +1.9pp 里有运气成分，样本只有 14 轮。</li>
    <li><b>PB 分位不是方向信号。</b>它衡量“贵不贵”，不预测“涨不涨”。2017、2019、2020、2024-2026 都是估值不便宜但继续上涨的年份，卖认购在这些月份反复被打穿。</li>
    <li><b>更好的用法是继续空仓。</b>闸门的作用是“不做没把握的月份”，而不是“换个方向继续做”。空仓期没有收入，但也没有亏损和保证金占用——这在回撤上体现得非常直接（42.9% vs 62.9%）。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 执行脚本 scripts/switch.py ·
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
  const V=DATA.variants;
  document.getElementById("sub").textContent =
    "在 dd80 计划上增加一条规则：PB 分位 ≥ 60% 时不空仓，改为卖出 ATM 认购 + 买入高 0.1 元认购（熊市认购价差）";

  document.getElementById("banner").innerHTML =
    "<b>结论先说：不划算。</b>改成卖认购后，年化从 30.0% 只升到 30.1%，最大回撤却从 42.9% 涨到 62.9%。"+
    "认购价差 105 轮累计 −2,570 元/组，本身是负期望——上证50 这 11 年整体上行，卖认购是在逆势收小钱。";

  const tb=document.querySelector("#table-main tbody");
  [["gated","仅认沽（空仓等）"],["switch60","PB≥60% 改卖认购"],["switch80","仅 PB≥80% 才卖认购"],["call_only","只卖认购（对照）"]].forEach(function(row){
    const v=V[row[0]];
    const tr=document.createElement("tr");
    if(row[0]==="gated") tr.className="key";
    tr.innerHTML='<th scope="row">'+row[1]+'</th><td>'+v.rounds+'</td><td>'+v.calls+'</td>'+
      '<td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td><td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>';
    tb.appendChild(tr);
  });

  const cs=DATA.call_stats;
  const cbt=document.querySelector("#table-call tbody");
  [
    ["轮数", cs.call_n], ["单组累计盈亏", fmt(cs.call_sum)+" 元"],
    ["单组平均盈亏", fmt(cs.call_avg)+" 元"], ["胜率", pct(cs.call_win)],
    ["平均权利金", fmt(cs.call_credit)+" 元"], ["平均平仓成本", fmt(cs.call_cost)+" 元"],
    ["PB≥60% 的轮数 / 累计", cs.used_n+" 轮 / "+fmt(cs.used_sum)+" 元"],
  ].forEach(function(r){
    cbt.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td>'+r[1]+'</td></tr>';
  });

  const wb=document.querySelector("#table-worst tbody");
  cs.worst.forEach(function(x){
    wb.innerHTML+='<tr><th scope="row">'+x.entry+'</th><td>'+x.K.toFixed(3)+'</td>'+
      '<td>'+x.S.toFixed(3)+" → "+x.Sx.toFixed(3)+'</td>'+
      '<td class="neg">'+fmt(x.pnl)+'</td></tr>';
  });

  const yb=document.querySelector("#table-year tbody");
  Object.keys(DATA.yearly).sort().forEach(function(y){
    const v=DATA.yearly[y];
    yb.innerHTML+='<tr><th scope="row">'+y+'</th><td class="'+(v.pnl>=0?"pos":"neg")+'">'+fmt(v.pnl)+'</td>'+
      '<td>'+v.rounds+'</td><td>'+v.calls+'</td></tr>';
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_gated},
    {color:"#b91c1c", points:DATA.eq_switch},
    {color:"#b45309", points:DATA.eq_switch80},
  ]);
  document.getElementById("cap").textContent =
    "红线（PB≥60% 卖认购）在 2017、2020 年的回撤明显更深；橙线只在 PB≥80% 时才卖认购，曲线基本贴着灰线。";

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
    d = json.load(open(os.path.join(OUT, "switch_report.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "switch_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
