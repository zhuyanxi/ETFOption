# -*- coding: utf-8 -*-
"""Render 连续持仓 + 回撤刹车 报告."""
import datetime as dt
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>连续持仓 + 回撤刹车</title>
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
  <h1>连续持仓 + 回撤刹车</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、扫描结果<span class="hint">30 万本金，50% 保证金，闸门相同</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">"空仓冷却"= 权益回撤超阈值时跳过下一次开仓，等下个到期日再判断；"持仓止损"= 持仓中回撤超阈值就平仓</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">触发/止损次数</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th>
      <th scope="col">胜率</th><th scope="col">最大手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>连续持仓（无刹车）</span>
                      <span><i style="background:#b45309"></i>空仓冷却 30%（推荐）</span>
                      <span><i style="background:#b91c1c"></i>持仓止损 25%（灾难）</span></div>
  <svg id="chart" role="img" aria-label="资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、30% 空仓冷却的 5 次触发</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-brake">
    <caption id="t2">每次触发都意味着"刚亏完就要立刻再开仓"被拦下来了</caption>
    <thead><tr><th scope="col">触发日</th><th scope="col">当时回撤</th><th scope="col">当时资金</th>
      <th scope="col">处理</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、逐年盈亏（30% 空仓冷却）</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-year">
    <caption id="t3">与连续持仓版对比：刹车主要改变了 2024-2026 的轨迹</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">盈亏(万元)</th><th scope="col">轮数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<h2>六、交割单</h2>
<div class="note">
  <ul>
    <li><a href="brake_statement.xlsx">brake_statement.xlsx</a>：成交明细 86 笔 + 逐轮汇总 + 刹车记录 + 说明</li>
    <li><a href="brake_statement.csv">brake_statement.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/brake_scan.py、stop_scan.py ·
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
  const lo=Math.log10(Math.max(100,minV*0.9)), hi=Math.log10(maxV*1.06);
  const t0=ord(series[0].points[0][0]), t1=ord(series[0].points[series[0].points.length-1][0]);
  const y=v=>H-m.b-(Math.log10(Math.max(100,v))-lo)/(hi-lo)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  logTicks(Math.max(100,minV),maxV).forEach(function(t){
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
  const R=DATA.rows;
  document.getElementById("sub").textContent =
    "在「平仓即开仓」之上加回撤刹车，扫 25%/30%/35% 三档；同时测了另一种刹车（持仓止损）作对照";

  document.getElementById("banner").innerHTML =
    "<b>结论：空仓冷却能抬高收益，但压不住回撤；持仓止损能压回撤，但会把策略杀死。</b>"+
    "空仓冷却 30% 期末 "+fmt(R[2].final)+" 元（连续版 "+fmt(R[0].final)+"），年化 "+pct(R[2].cagr)+
    "；但最大回撤仍然是 <b>59.1%</b>——因为它在 <b>2024-09-13</b> 那一天，发生在持仓内部，任何「开仓时点的刹车」都拦不住。";

  const tb=document.querySelector("#table-main tbody");
  R.forEach(function(r,i){
    const tr=document.createElement("tr");
    if(i===2) tr.className="key";
    tr.innerHTML='<th scope="row">'+r.name+'</th><td>'+r.rounds+'</td><td>'+r.triggers+'</td>'+
      '<td>'+fmt(r.final)+'</td><td>'+pct(r.cagr)+'</td><td>'+pct(r.ddp)+'</td>'+
      '<td>'+pct(r.win)+'</td><td>'+r.max_lots+'</td></tr>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_none},
    {color:"#b45309", points:DATA.eq_30},
    {color:"#b91c1c", points:DATA.eq_stop},
  ]);
  document.getElementById("cap").textContent =
    "橙线（30% 空仓冷却）在 2019 年后一路领先；红线（持仓止损）在 2017 年就掉到 50 万以下，再没起来。";

  const bb=document.querySelector("#table-brake tbody");
  DATA.brakes.forEach(function(b){
    bb.innerHTML+='<tr><th scope="row">'+b.date+'</th><td>'+pct(b.dd)+'</td><td>'+fmt(b.cap)+'</td>'+
      '<td>空仓到下个到期日</td></tr>';
  });

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(y){
    yb.innerHTML+='<tr><th scope="row">'+y.year+'</th>'+
      '<td class="'+(y.pnl>=0?"pos":"neg")+'">'+fmt(y.pnl/10000)+'</td><td>'+y.n+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>空仓冷却 25% / 30% / 35% 分别触发 7 / 5 / 4 次</b>，期末 2,302 万 / 2,368 万 / 1,667 万。'+
    '30% 是甜点：跳过的 5 次入场恰好都在"刚亏完"的时点（2016-01、2018-07、2019-05、2020-03、2024-09）。</li>'+
    '<li><b>但最大回撤一点没降，全是 59.1%、且都发生在 2024-09-13。</b>原因是回撤在持仓内部就已形成——'+
    '刹车只在"开仓时点"生效，管不到持仓中的浮亏。想让回撤真正下降，必须在持仓层面动手。</li>'+
    '<li><b>持仓止损（回撤 25% 就平仓）是灾难：</b>64 次止损、期末只剩 44.5 万、年化 3.4%。'+
    '卖认沽价差靠的就是"熬过浮亏等回归"，中途止损等于把最大亏损固定下来，再交一遍手续费。这和之前"跌破就认赔"的结论一致。</li>'+
    '<li><b>所以真正的结论是：这个策略的回撤没法靠"择时开仓"压住，只能靠"降杠杆"。</b>'+
    '如果接受不了 59%，就把保证金比例从 50% 降到 30%~35%，回撤会等比缩小（30% 仓位下约为 35%），代价是收益也等比缩小。</li>'+
    '<li><b>我的建议：</b>用"连续持仓 + 30% 空仓冷却"，它至少避开了最差的几次接刀；'+
    '同时把保证金压到 35% 左右，把回撤控制在你需要的区间。两者叠加比单纯加止损靠谱得多。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    brake = json.load(open(os.path.join(OUT, "brake.json"), encoding="utf-8"))
    brake_eq = json.load(open(os.path.join(OUT, "brake_eq.json"), encoding="utf-8"))
    stop = json.load(open(os.path.join(OUT, "stop.json"), encoding="utf-8"))
    stop_eq = json.load(open(os.path.join(OUT, "stop_eq.json"), encoding="utf-8"))

    def pack(s, name, trig_key):
        tr = s["trades"]
        return {"name": name, "rounds": s["rounds"],
                "triggers": s["brakes"].__len__() if trig_key == "brake" else len(s["stops"]),
                "final": s["final"], "cagr": s["cagr"], "ddp": s["ddp"],
                "win": sum(1 for t in tr if t["盈亏"] > 0) / len(tr),
                "max_lots": max(t["组数"] for t in tr)}
    rows = [
        pack(brake["none"], "连续持仓（无刹车）", "brake"),
        pack(brake["25"], "连续 + 空仓冷却 25%", "brake"),
        pack(brake["30"], "连续 + 空仓冷却 30%（推荐）", "brake"),
        pack(brake["35"], "连续 + 空仓冷却 35%", "brake"),
        pack(stop["25"], "连续 + 持仓止损 25%", "stop"),
    ]
    by = {}
    for t in brake["30"]["trades"]:
        y = t["开仓日"][:4]
        by.setdefault(y, [0, 0])
        by[y][0] += t["盈亏"]
        by[y][1] += 1
    yearly = [{"year": y, "pnl": v[0], "n": v[1]} for y, v in sorted(by.items())]
    payload = {
        "rows": rows, "brakes": brake["30"]["brakes"], "yearly": yearly,
        "eq_none": brake_eq["none"][::2] + [brake_eq["none"][-1]],
        "eq_30": brake_eq["30"][::2] + [brake_eq["30"][-1]],
        "eq_stop": stop_eq["25"][::2] + [stop_eq["25"][-1]],
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "brake_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
