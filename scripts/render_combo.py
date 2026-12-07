# -*- coding: utf-8 -*-
"""Render 组合方案(35% 保证金 + 30% 冷却) 完整报告."""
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
<title>连续持仓 + 30% 冷却 + 35% 保证金</title>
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
  ul.kpis{list-style:none;margin:18px 0 0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(165px,1fr))}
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
  .scroll{max-block-size:640px}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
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
  <h1>连续持仓 + 30% 回撤冷却 + 35% 保证金</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<ul class="kpis" id="kpis"></ul>

<h2>一、仓位对比<span class="hint">同一套连续持仓 + 冷却规则，只改保证金比例</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">30 万本金，2.5 元/张/边；冷却阈值 30%</caption>
    <thead><tr><th scope="col">保证金比例</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th><th scope="col">年化/回撤</th><th scope="col">最大手数</th><th scope="col">冷却触发</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#b45309"></i>35%（组合方案）</span>
                      <span><i style="background:#64748b"></i>40%</span>
                      <span><i style="background:#7c3aed"></i>30%</span></div>
  <svg id="chart" role="img" aria-label="不同仓位的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、每轮持仓明细<span class="hint">86 轮，全部列出</span></h2>
<div class="table-wrapper scroll" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-rounds">
    <caption id="t2">开仓日 → 平仓日（到期前第 6 个交易日）、行权价、组数、权利金/宽度、标的开平、单组盈亏、轮次盈亏、平仓后资金</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">到期月</th>
      <th scope="col">行权价</th><th scope="col">组数</th><th scope="col">权利金/宽度</th>
      <th scope="col">标的开仓</th><th scope="col">标的平仓</th>
      <th scope="col">单组盈亏</th><th scope="col">盈亏</th><th scope="col">平仓后资金</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、冷却触发记录<span class="hint">权益回撤超 30% 时跳过下一次开仓</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-brake">
    <caption id="t3">35% 仓位下只触发 4 次，且几乎不影响最终结果</caption>
    <thead><tr><th scope="col">触发日</th><th scope="col">当时回撤</th><th scope="col">当时资金</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、逐年盈亏</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t4" tabindex="0">
  <table id="table-year">
    <thead><tr><th scope="col">年份</th><th scope="col">盈亏(万元)</th><th scope="col">轮数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>六、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<h2>七、交割单</h2>
<div class="note">
  <ul>
    <li><a href="combo_statement.xlsx">combo_statement.xlsx</a>：成交明细 86 笔 + 逐轮汇总 + 刹车记录 + 说明</li>
    <li><a href="combo_statement.csv">combo_statement.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/combo_run.py ·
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
  const C=DATA.combo, R=DATA.rows;
  document.getElementById("sub").textContent =
    "平仓即开仓 + 权益回撤超 30% 时空仓一个周期 + 35% 保证金；闸门（PB 分位<60% 且权利金≥30%）不变";

  document.getElementById("banner").innerHTML =
    "<b>结果：期末 "+fmt(C.final)+" 元，年化 "+pct(C.cagr)+"，最大回撤 "+pct(C.ddp)+"，最大手数 "+C.max_lots+" 组。</b>"+
    "回撤从 50% 仓位的 59.1% 压到 45.5%，代价是收益从 2,368 万降到 620 万。<b>但要注意：35% 仓位下冷却几乎不起作用</b>——"+
    "无冷却版是 "+fmt(DATA.f35.final)+" 元、回撤 "+pct(DATA.f35.ddp)+"，和加冷却几乎一样。";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(C.final)+" 元", "总收益 "+pct(C.final/300000-1)],
    ["年化", pct(C.cagr), "11.74 年"],
    ["最大回撤", pct(C.ddp), fmt(C.dd)+" 元"],
    ["轮数", C.rounds, "全部有成交"],
    ["胜率", pct(C.win), C.win_n+" / "+C.rounds],
    ["最大手数", C.max_lots, "每条腿 "+C.max_lots+" 张"],
    ["冷却触发", C.brakes.length, "跳过下一次开仓"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#table-main tbody");
  R.forEach(function(r,i){
    const tr=document.createElement("tr");
    if(r.key) tr.className="key";
    tr.innerHTML='<th scope="row">'+r.frac+'</th><td>'+fmt(r.final)+'</td><td>'+pct(r.cagr)+'</td>'+
      '<td>'+pct(r.ddp)+'</td><td>'+(r.cagr/r.ddp).toFixed(2)+'</td><td>'+r.max_lots+'</td><td>'+r.brakes+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#b45309", points:DATA.eq_35},
    {color:"#64748b", points:DATA.eq_40},
    {color:"#7c3aed", points:DATA.eq_30},
  ]);
  document.getElementById("cap").textContent =
    "三条线形状几乎一样，只是等比缩放——仓位就是杠杆，不改变策略形态。";

  const rb=document.querySelector("#table-rounds tbody");
  DATA.detail.forEach(function(r,i){
    rb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+r.entry+'</td><td>'+r.exit+'</td>'+
      '<td>'+r.expiry+'</td><td>'+r.k1.toFixed(3)+' / '+r.k2.toFixed(3)+'</td><td>'+r.lots+'</td>'+
      '<td>'+pct(r.ratio)+'</td><td>'+r.S_in.toFixed(3)+'</td><td>'+r.S_out.toFixed(3)+'</td>'+
      '<td class="'+(r.per>=0?"pos":"neg")+'">'+r.per.toFixed(1)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td><td>'+fmt(r.cap_after)+'</td></tr>';
  });

  const bb=document.querySelector("#table-brake tbody");
  C.brakes.forEach(function(b){
    bb.innerHTML+='<tr><th scope="row">'+b.date+'</th><td>'+pct(b.dd)+'</td><td>'+fmt(b.cap)+'</td></tr>';
  });

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(y){
    yb.innerHTML+='<tr><th scope="row">'+y.year+'</th>'+
      '<td class="'+(y.pnl>=0?"pos":"neg")+'">'+fmt(y.pnl/10000)+'</td><td>'+y.n+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>仓位就是杠杆：</b>30% / 35% / 40% / 50% 四档，期末 439 万 / 620 万 / 882 万 / 2,368 万，回撤 40.2% / 45.5% / 50.3% / 59.1%——'+
    '基本是等比的，年化/回撤稳定在 0.64~0.76。</li>'+
    '<li><b>35% 仓位下冷却几乎没用：</b>无冷却 621.4 万、有冷却 620.2 万，差 1 万。'+
    '之前 50% 仓位下冷却能多赚 700 万，是特定路径的运气（跳过的入场恰好是坏交易），不是稳健的 alpha。</li>'+
    '<li><b>所以这个组合的真实价值是"降杠杆",不是"加刹车"。</b>35% 保证金把单轮最坏情况从 −160 万压到约 −110 万，'+
    '回撤 45.5% 也更接近你能接受的水平。</li>'+
    '<li><b>手数：</b>最大 '+C.max_lots+' 组，约为 50% 仓位版的 1/5，流动性完全不是问题。</li>'+
    '<li><b>建议：</b>如果目标是"回撤不超过 50%、收益尽量高"，选 35% 或 40%（回撤 45.5% / 50.3%）；'+
    '如果回撤能放到 60%，50% 仓位的 2,368 万仍是收益最高的方案。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    combo = json.load(open(os.path.join(OUT, "combo.json"), encoding="utf-8"))
    eq = json.load(open(os.path.join(OUT, "combo_eq.json"), encoding="utf-8"))
    C = combo["combo"]

    def pack(s, frac, key=False):
        tr = s["trades"]
        return {"frac": str(frac) + "%", "final": s["final"], "cagr": s["cagr"], "ddp": s["ddp"],
                "max_lots": max(t["组数"] for t in tr), "brakes": len(s["brakes"]), "key": key}
    rows = [pack(combo["f30"], 30), pack(C, 35, True), pack(combo["f40"], 40), pack(combo["f50"], 50)]
    by = {}
    for t in C["trades"]:
        y = t["开仓日"][:4]
        by.setdefault(y, [0, 0])
        by[y][0] += t["盈亏"]
        by[y][1] += 1
    yearly = [{"year": y, "pnl": v[0], "n": v[1]} for y, v in sorted(by.items())]
    tr = C["trades"]
    payload = {
        "combo": {"final": C["final"], "cagr": C["cagr"], "ddp": C["ddp"], "dd": C["dd"],
                  "rounds": C["rounds"], "max_lots": max(t["组数"] for t in tr),
                  "win": sum(1 for t in tr if t["盈亏"] > 0) / len(tr),
                  "win_n": sum(1 for t in tr if t["盈亏"] > 0),
                  "brakes": C["brakes"]},
        "f35": {"final": combo["f35"]["final"], "ddp": combo["f35"]["ddp"]},
        "rows": rows, "detail": C["detail"], "yearly": yearly,
        "eq_30": eq["f30"][::2] + [eq["f30"][-1]],
        "eq_35": eq["combo"][::2] + [eq["combo"][-1]],
        "eq_40": eq["f40"][::2] + [eq["f40"][-1]],
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "combo_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
