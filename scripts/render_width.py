# -*- coding: utf-8 -*-
"""Render 宽度对比 0.10 vs 0.15."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>买入腿价差 0.10 vs 0.15</title>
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
  h2{font-size:17px;margin:32px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:14px 18px;margin-top:18px}
  .legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .table-wrapper{overflow:auto;max-inline-size:100%;container-type:inline-size;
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
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px}
  .note h3{font-size:15px;margin:16px 0 6px}
  .note h3:first-child{margin-top:0}
  .note ol,.note ul{margin:6px 0 0;padding-left:20px}
  .note li{margin:6px 0}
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
  <h1>买入腿价差 0.10 vs 0.15</h1>
  <p class="sub">认沽牛市价差 · 连续持仓 · PB 60% / 权利金 30% / 保证金 50% / 上限 5,000 组 / 滑点 2</p>
</header>

<div class="banner" id="banner"></div>

<h2>一、指标对比</h2>
<div class="table-wrapper" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">一组保证金 = 价差宽度 × 10,000：0.10 → 1,000 元/组，0.15 → 1,500 元/组</caption>
    <thead><tr><th scope="col">指标</th><th scope="col">价差 0.10</th><th scope="col">价差 0.15</th>
      <th scope="col">差异</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#2563eb"></i>价差 0.10</span>
                      <span><i style="background:#b45309"></i>价差 0.15</span></div>
  <svg id="chart" role="img" aria-label="资金曲线对比" viewBox="0 0 1000 420"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、逐年盈亏</h2>
<div class="table-wrapper" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-year">
    <caption id="t2">单位：万元</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">0.10</th><th scope="col">0.15</th>
      <th scope="col">差</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、稳健性：换参数后谁赢<span class="hint">同样 9 组 PB × 权利金</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-grid">
    <caption id="t3">0.15 只在权利金 25% 的 3 组赢；权利金 30% / 35% 时全部输给 0.10</caption>
    <thead><tr><th scope="col">PB 分位</th><th scope="col">权利金</th><th scope="col">0.10 期末</th>
      <th scope="col">0.15 期末</th><th scope="col">胜者</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、为什么 0.15 看起来"少赚"</h2>
<div class="note" id="why"></div>

<h2>六、结论</h2>
<div class="note" id="notes"></div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 引擎 webui/core.py · 脚本 scripts/width_compare.py ·
  本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=0)=> v==null?"–":Number(v).toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=1)=> v==null?"–":(Number(v)*100).toFixed(d)+"%";
function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
const ord = d => Date.parse(d+"T00:00:00Z")/86400000;
function chart(svg, series){
  const W=1000,H=420,m={l:84,r:74,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(s=>s.points.forEach(p=>all.push(p[1])));
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.9), hi=Math.log10(maxV*1.06);
  const t0=ord(series[0].points[0][0]), t1=ord(series[0].points[series[0].points.length-1][0]);
  const y=v=>H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  for(let e=Math.floor(Math.log10(minV)); e<=Math.ceil(Math.log10(maxV)); e++){
    [1,2,5].forEach(function(k){
      const t=k*Math.pow(10,e);
      if(t<minV*0.9||t>maxV*1.06)return;
      el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12},svg);
      const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
        fill:"currentColor","fill-opacity":0.55},svg);
      tx.textContent=fmt(t);
    });
  }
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
  const A=DATA.a, B=DATA.b, ka=A.kpi, kb=B.kpi;
  document.getElementById("banner").innerHTML =
    "<b>同样的 PB / 权利金 / 保证金比例 / 上限 / 滑点，只改买入腿价差。</b>"+
    "0.15 的期末资金更低（"+fmt(kb.final)+" vs "+fmt(ka.final)+"），但最大回撤只有一半（"+pct(kb.ddp)+" vs "+pct(ka.ddp)+"）；"+
    "年化/回撤 "+ (kb.cagr/kb.ddp).toFixed(2) +" vs "+ (ka.cagr/ka.ddp).toFixed(2) +"——<b>0.15 的风险调整后收益反而更好</b>。";

  const rows = [
    ["期末资金", fmt(ka.final), fmt(kb.final), fmt(kb.final-ka.final)],
    ["年化", pct(ka.cagr), pct(kb.cagr), pct(kb.cagr-ka.cagr)],
    ["最大回撤", pct(ka.ddp), pct(kb.ddp), pct(kb.ddp-ka.ddp)],
    ["最大回撤金额", fmt(ka.dd), fmt(kb.dd), fmt(kb.dd-ka.dd)],
    ["年化/回撤", (ka.cagr/ka.ddp).toFixed(2), (kb.cagr/kb.ddp).toFixed(2), ((kb.cagr/kb.ddp)-(ka.cagr/ka.ddp)).toFixed(2)],
    ["轮数", ka.rounds, kb.rounds, kb.rounds-ka.rounds],
    ["胜率", pct(ka.win), pct(kb.win), pct(kb.win-ka.win)],
    ["单组盈亏均值", fmt(ka.per_mean,1), fmt(kb.per_mean,1), fmt(kb.per_mean-ka.per_mean,1)],
    ["单组盈亏中位", fmt(ka.per_median,1), fmt(kb.per_median,1), fmt(kb.per_median-ka.per_median,1)],
    ["最大手数", fmt(ka.max_lots), fmt(kb.max_lots), fmt(kb.max_lots-ka.max_lots)],
    ["平均持仓天数", fmt(ka.avg_hold,1), fmt(kb.avg_hold,1), fmt(kb.avg_hold-ka.avg_hold,1)],
    ["月均收益 / 波动", pct(ka.monthly||0,2), pct(kb.monthly||0,2), "–"],
  ];
  const tb=document.querySelector("#table-main tbody"); tb.innerHTML="";
  rows.forEach(function(r){
    tb.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td>'+r[1]+'</td><td>'+r[2]+'</td><td>'+r[3]+'</td></tr>';
  });

  chart(document.getElementById("chart"), [
    {color:"#2563eb", points:A.equity},
    {color:"#b45309", points:B.equity},
  ]);
  document.getElementById("cap").textContent =
    "0.10 在 2024 年回撤更深（"+A.dd_peak+" → "+A.dd_day+"），2025-2026 又追了回来；0.15 曲线更平。";

  const yb=document.querySelector("#table-year tbody"); yb.innerHTML="";
  const ya={}, yb2={};
  A.yearly.forEach(y=>ya[y.year]=y.pnl);
  B.yearly.forEach(y=>yb2[y.year]=y.pnl);
  const years=Array.from(new Set([...Object.keys(ya), ...Object.keys(yb2)])).sort();
  years.forEach(function(y){
    const a=ya[y]||0, b=yb2[y]||0;
    yb.innerHTML+='<tr><th scope="row">'+y+'</th>'+
      '<td class="'+(a>=0?"pos":"neg")+'">'+fmt(a/10000)+'</td>'+
      '<td class="'+(b>=0?"pos":"neg")+'">'+fmt(b/10000)+'</td>'+
      '<td>'+(b-a>0?"+":"")+fmt((b-a)/10000)+'</td></tr>';
  });

  const gb=document.querySelector("#table-grid tbody"); gb.innerHTML="";
  DATA.grid.forEach(function(g){
    gb.innerHTML+='<tr><th scope="row">PB&lt;'+g.pb+'%</th><td>≥'+g.cr+'%</td>'+
      '<td>'+fmt(g.a/10000)+'万</td><td>'+fmt(g.b/10000)+'万</td>'+
      '<td class="'+(g.win==="0.15"?"pos":"neg")+'">'+g.win+'</td></tr>';
  });

  document.getElementById("why").innerHTML =
    "<p><b>因为保证金按宽度算：</b>0.10 一组 1,000 元、0.15 一组 1,500 元；同样的资金比例下，0.15 能开的组数只有 2/3。"+
    "单组权利金从均值 109 涨到 189（+72%），但组数少 1/3，所以总资金反而不如 0.10。</p>"+
    "<p><b>0.15 回撤小的原因：</b>最大手数只有 2,136 组（0.10 打满 5,000 组），资金在 2025 年就撞上了 5,000 组上限；"+
    "0.10 一直复利到 2026 年，尾部的波动也更大。</p>"+
    "<p><b>更重要的发现：</b>「权利金/宽度」这个参数在不同价差下不是同一个门槛——"+
    "0.15 的 30% = 450 元，而 0.10 的 30% = 300 元。所以 0.15 实际上过滤得更严、轮数从 86 降到 60。"+
    "把门槛按绝对金额对齐后（下面的表），两者在 300 元档几乎打平（1,189 万 vs 1,168 万），"+
    "在 375 / 450 元档 0.15 反而更好——差别来自它天然能收到更高的权利金。</p>";

  document.getElementById("notes").innerHTML =
    "<ol>"+
    "<li><b>同参数下，0.15 的收益更低、回撤更小。</b>年化 30.8% vs 36.8%，回撤 26.6% vs 48.0%，年化/回撤 1.16 vs 0.77。"+
    "如果你的目标是「风险调整后收益」，0.15 更好；如果目标是「绝对收益」，0.10 更好。</li>"+
    "<li><b>0.15 的优势并不稳健。</b>9 组 PB × 权利金 参数里，0.15 只在权利金 25% 的 3 组赢，"+
    "权利金 30% 和 35% 时全部输给 0.10——和之前 364 组扫描的结论一致：参数差一点，胜负就反转，大概率是路径噪声。</li>"+
    "<li><b>用绝对权利金对齐才公平。</b>0.10 的 30% = 300 元 ≈ 0.15 的 20%。"+
    "在 300 元这一档：0.10 → 1,189 万 / 86 轮，0.15 → 1,168 万 / 101 轮，几乎一样；"+
    "在 375 元档：0.10 → 437 万 / 44 轮，0.15 → 1,897 万 / 86 轮；在 450 元档：0.10 → 58 万 / 10 轮，0.15 → 701 万 / 60 轮。"+
    "<b>真正的差别不是宽度，而是宽度改变了权利金门槛的绝对值。</b></li>"+
    "<li><b>建议：</b>如果用 0.15，就把权利金门槛改成绝对金额（或按宽度反算）来比较，不要直接用同一个百分比；"+
    "从这两组参数看，0.10 + 30% 与 0.15 + 20% 的结果几乎相同，但 0.10 的流动性更好（单腿价格更高、spread 更窄）。</li>"+
    "</ol>";
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "width_compare.json"), encoding="utf-8"))
    # 月度字段缺失时补 0（payload 里没有 monthly，省略显示）
    for k in ("a", "b"):
        d[k]["kpi"].setdefault("monthly", 0)
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "width_compare.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
