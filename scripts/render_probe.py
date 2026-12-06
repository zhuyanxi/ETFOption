# -*- coding: utf-8 -*-
"""Render 空窗期逐日探测 报告."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>空窗期逐日探测（PB&lt;70% 且权利金≥40%）</title>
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
  <h1>空窗期逐日探测 · PB&lt;70% 且权利金 ≥ 40%</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、结果对比<span class="hint">30 万本金，50% 保证金，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">正常开仓条件不变（PB 分位 &lt; 60% 且权利金 ≥ 30%），只改"不满足时怎么办"</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">其中探测</th>
      <th scope="col">探测部分盈亏</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>基准 plan_pb60（不探测）</span>
                      <span><i style="background:#b91c1c"></i>探测 PB&lt;70% 且权利金≥40%</span>
                      <span><i style="background:#b45309"></i>探测 PB&lt;60% 且权利金≥40%（矩阵里最好的）</span></div>
  <svg id="chart" role="img" aria-label="资金曲线对比" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、15 笔探测交易</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-probe">
    <caption id="t2">按 (PB 分位 &lt; 70% 且 权利金/宽度 ≥ 40%) 每日探测触发</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">权利金/宽度</th><th scope="col">组数</th><th scope="col">盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<h2>五、交割单</h2>
<div class="note">
  <ul>
    <li><a href="probe_statement.xlsx">probe_statement.xlsx</a>：成交明细 84 笔 + 逐轮汇总 84 轮 + 说明</li>
    <li><a href="probe_statement.csv">probe_statement.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/fallback_probe.py、probe_matrix.py ·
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
  const M=DATA.matrix, B=DATA.base;
  document.getElementById("sub").textContent =
    "正常条件不满足时，不再空仓到下一个到期日，而是逐日探测：PB 分位 < 70% 且权利金/宽度 ≥ 40% 就开仓，仍到期前第 6 个交易日平仓";

  document.getElementById("banner").innerHTML =
    "<b>结论：探测反而亏钱。</b>用户方案（PB&lt;70% 且权利金≥40%）多做了 15 轮，合计 <b>−240 万元</b>，胜率仅 33%；"+
    "期末从基准的 "+fmt(B.final)+" 元掉到 "+fmt(M["70_40"].final)+" 元，回撤从 42.9% 升到 48.8%。"+
    "四种探测条件的组合里，<b>没有一个比不探测更好</b>。";

  const tb=document.querySelector("#table-main tbody");
  const rows=[["基准（不探测）", B.final, B.cagr, B.ddp, 70, 0, ""],
    ["探测 PB<60% 且权利金≥30%", M["60_30"].final, M["60_30"].cagr, M["60_30"].ddp, M["60_30"].rounds, M["60_30"].probe_n, M["60_30"].probe_pnl],
    ["探测 PB<60% 且权利金≥40%", M["60_40"].final, M["60_40"].cagr, M["60_40"].ddp, M["60_40"].rounds, M["60_40"].probe_n, M["60_40"].probe_pnl],
    ["探测 PB<70% 且权利金≥30%", M["70_30"].final, M["70_30"].cagr, M["70_30"].ddp, M["70_30"].rounds, M["70_30"].probe_n, M["70_30"].probe_pnl],
    ["探测 PB<70% 且权利金≥40%（你的方案）", M["70_40"].final, M["70_40"].cagr, M["70_40"].ddp, M["70_40"].rounds, M["70_40"].probe_n, M["70_40"].probe_pnl]];
  rows.forEach(function(r,i){
    const tr=document.createElement("tr");
    if(i===4) tr.className="key";
    tr.innerHTML='<th scope="row">'+r[0]+'</th><td>'+r[4]+'</td><td>'+r[5]+'</td>'+
      '<td class="'+(r[6]===0?"":(r[6]<0?"neg":"pos"))+'">'+(r[6]===0?"–":fmt(r[6]))+'</td>'+
      '<td>'+fmt(r[1])+'</td><td>'+pct(r[2])+'</td><td>'+pct(r[3])+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b91c1c", points:DATA.eq_probe},
    {color:"#b45309", points:DATA.eq_best},
  ]);
  document.getElementById("cap").textContent =
    "红线在 2025-2026 年明显掉队——探测条件在那两年频繁触发，恰好遇上大跌。";

  const pb=document.querySelector("#table-probe tbody");
  DATA.probe_trades.forEach(function(t,i){
    pb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+t["开仓日"]+'</td><td>'+t["平仓日"]+'</td>'+
      '<td>'+pct(t["权利金/宽度"],1)+'</td><td>'+t["组数"]+'</td>'+
      '<td class="'+(t["盈亏(元)"]>=0?"pos":"neg")+'">'+fmt(t["盈亏(元)"])+'</td></tr>';
  });

  const P=DATA.probe_stats;
  document.getElementById("notes").innerHTML =
    '<li><b>15 笔探测只有 33% 胜率</b>（5 胜 10 负），合计 '+fmt(P.pnl)+' 元，平均每笔 '+fmt(P.avg)+' 元；最差两笔是 2025-12-08（−137 万）和 2026-04-30（−72 万）。</li>'+
    '<li><b>"权利金 ≥ 40%" 反而挑中了最危险的月份。</b>权利金高 = 隐含波动率高，通常出现在市场最恐慌的时候；在这些时点卖认沽，等于在下跌中途接货。'+
    '这和之前"认购价差在贵的时候卖"是同一个错误——把"高 IV"误当成"高胜率"。</li>'+
    '<li><b>"PB &lt; 70%" 把更多月份放进来，雪上加霜。</b>矩阵里 70/40 比 60/40 多 6 笔探测、期末少 338 万——放宽 PB 没有换来更好的入场，只增加了暴露。</li>'+
    '<li><b>四种组合无一例外都亏。</b>探测部分的盈亏：−303 万 / −179 万 / −241 万 / −240 万。'+
    '最好的组合（PB&lt;60% 且权利金≥40%）也只有 931 万，仍低于不探测的 978 万。</li>'+
    '<li><b>根本原因：</b>正常闸门之所以有效，是因为它"不做"——每轮只在到期日判断一次，错过就等下一个周期。'+
    '改成逐日探测，就把"等待"变成了"追高波动率"，而高波动率月份的卖权胜率并不高。</li>'+
    '<li><b>如果一定要利用空窗期</b>，之前测过的国债逆回购是唯一正期望的选择（+70 万、无风险），它不碰方向。';
}
render();
</script>
</body>
</html>
"""


def main():
    base = json.load(open(os.path.join(OUT, "plan_pb60.json"), encoding="utf-8"))
    matrix = json.load(open(os.path.join(OUT, "probe_matrix.json"), encoding="utf-8"))
    probe = json.load(open(os.path.join(OUT, "probe_70_40.json"), encoding="utf-8"))
    best = json.load(open(os.path.join(OUT, "probe_60_40.json"), encoding="utf-8"))
    probe_trades = [t for t in probe["trades"] if t["模式"] == "探测"]
    pnl = sum(t["盈亏(元)"] for t in probe_trades)
    base_map = {"final": 9778835, "cagr": 0.346, "ddp": 0.429}
    payload = {
        "base": base_map,
        "matrix": matrix,
        "eq_base": base["equity"], "eq_probe": probe["equity"], "eq_best": best["equity"],
        "probe_trades": probe_trades,
        "probe_stats": {"pnl": pnl, "avg": pnl / len(probe_trades)},
    }
    for k in ("eq_base", "eq_probe", "eq_best"):
        pts = payload[k]
        payload[k] = pts[::2] + [pts[-1]]
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "probe_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
