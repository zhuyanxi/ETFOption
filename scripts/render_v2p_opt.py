# -*- coding: utf-8 -*-
"""Render the V2+ valuation-filter optimisation report."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
YEARS = 11.74

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>V2+ 优化：估值（PE/PB）与 IV 分位过滤</title>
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
  .cards{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));margin-top:18px}
  .cards div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .cards b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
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
  .hi{border-left:4px solid var(--acc)}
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
  <h1>V2+ 优化：估值（PE/PB）+ 隐含波动率分位过滤</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="cards">
  <div><b>估值数据</b>上证50 PE(TTM)/PB，2005-01 ~ 2026-11，月频 263 条</div>
  <div><b>IV 数据</b>自建 30 日 ATM IV，2015-02 ~ 2026-11，日频 2,864 条</div>
  <div><b>分位口径</b>PE/PB 滚动 5 年（60 个月）；IV 滚动 3 年（750 个交易日）</div>
  <div><b>资金口径</b>30 万 · 保证金 30% · 200 手上限 · 手续费 2.5 元/张/边</div>
</div>

<h2>一、五个版本的结果<span class="hint">年化按 2015-03 ~ 2026-11 统一 11.74 年计算</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1-h" tabindex="0">
  <table id="table-main">
    <caption id="t1-h">V2+ = 卖 ATM 认沽 + 买低 0.1 元认沽，到期前 6 个交易日平仓，权利金/宽度 ≥ 30%</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">单组平均盈亏</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th>
      <th scope="col">年化/回撤</th><th scope="col">OOS 年化</th><th scope="col">OOS 回撤%</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend" id="legend"></div>
  <svg id="chart" role="img" aria-label="各版本资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、阈值扫描<span class="hint">同样统一 11.74 年口径</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2-h" tabindex="0">
  <table id="table-sweep">
    <caption id="t2-h">阈值越松，交易越多、收益越接近基线；但回撤的改善是单调的</caption>
    <thead><tr><th scope="col">门槛</th><th scope="col">轮数</th><th scope="col">期末资金</th>
      <th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">年化/回撤</th>
      <th scope="col">OOS 年化</th><th scope="col">OOS 回撤%</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论</h2>
<div class="note hi">
  <ol>
    <li><b>PB 分位过滤是这次最有效的改动。</b>PB 低于近 5 年 60% 分位才开仓：轮数从 101 降到 70，期末资金反而从 160.7 万升到 175.1 万，最大回撤从 48.1% 砍到 27.5%，年化/回撤从 0.32 提到 0.59。OOS（2022 年起）年化 19.8%、回撤 21.2%，也优于基线的 15.7% / 23.2%。</li>
    <li><b>PE 过滤更“狠”，但代价是交易太少。</b>PE 低于 50% 分位才做：只剩 37 轮，2024-04 之后指数估值一直在 5 年中枢上方，策略已经 2 年半没有开仓（资金空转）。年化 12.3%、回撤 26.0%——回撤最小，但收益不如 PB 版本。</li>
    <li><b>IV 分位过滤无效，甚至有害。</b>“IV 高于 50% 分位才卖”只有 41 轮、年化 6.8%。因为 V2+ 本来就带“权利金/宽度 ≥ 30%”的过滤，高波动月份已经被自动选中；再按 IV 分位筛一遍，等于把好月份又筛掉一部分。</li>
    <li><b>估值 + 仓位动态调整没有优势。</b>“便宜时 40% 仓位、贵时 15%、极端高估不做”的结果是年化 13.7%、回撤 29.7%，不如直接固定 30% 仓位加 PB 过滤。</li>
    <li><b>要提醒的稳健性问题。</b>PB 阈值扫描不是单调的（30% → 13.2%、40% → 11.9%、50% → 14.3%、60% → 16.2%、70% → 13.7%），说明其中有一部分是运气。真正稳健的部分是“回撤减半”，而不是“收益提高”。建议用 PB&lt;60% 这种整数门槛，别再往下调参。</li>
  </ol>
</div>

<h2>五、建议的落地规则</h2>
<div class="note">
  <ol>
    <li>主策略保持不变：每月到期日收盘开 ATM/ATM−0.1 认沽价差，到期前 6 个交易日平仓，权利金 ≥ 宽度 30%。</li>
    <li>加一道估值闸门：<b>开仓日上证50的 PB 处于过去 5 年 60% 分位以下才开仓</b>，否则这个月空仓等下一次到期日。</li>
    <li>仓位维持 30% 保证金上限、200 手上限；不要因为“估值便宜”临时加杠杆（回测里动态调仓没跑赢固定仓位）。</li>
    <li>数据更新：PB/PE 月频，每月末更新一次即可；IV 日频只用于监控，不参与开仓判断。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite（期权日线、自建 IV）、乐咕乐股（上证50 PE/PB 月频）·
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
function chart(svg, series, labels){
  const W=960,H=400,m={l:74,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(function(s){s.points.forEach(function(p){all.push(p[1]);});});
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.9), hi=Math.log10(maxV*1.06);
  const y=function(v){return H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  logTicks(minV,maxV).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
  const stepLbl=Math.max(1,Math.round(labels.length/7));
  labels.forEach(function(lab,i){
    const last=i===labels.length-1;
    if(!last && (i%stepLbl!==0 || labels.length-1-i<stepLbl*0.6))return;
    const tx=el("text",{x:last?W-m.r:x(i),y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=lab;
  });
  series.forEach(function(s){
    const d=s.points.map(function(p,j){return (j?"L":"M")+x(j).toFixed(1)+","+y(p[1]).toFixed(1);}).join(" ");
    el("path",{d:d,fill:"none",stroke:s.color,"stroke-width":1.6,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  const V=DATA.variants;
  document.getElementById("sub").textContent =
    "在 V2+（认沽牛市价差、到期前 6 个交易日平仓、权利金 ≥ 宽度 30%）上加估值/IV 分位过滤，" +
    "30 万本金、保证金 30%、200 手封顶、手续费 2.5 元/张/边";

  const tb=document.querySelector("#table-main tbody");
  DATA.order.forEach(function(name){
    const v=V[name];
    const cagr=(v.final/DATA.initial)**(1/11.74)-1;
    const row=document.createElement("tr");
    if(name==="PB 分位 < 60%") row.className="key";
    row.innerHTML='<th scope="row">'+name+'</th><td>'+v.rounds+'</td><td>'+fmt(v.avg)+'</td>'+
      '<td>'+fmt(v.final)+'</td><td>'+pct(cagr)+'</td><td>'+pct(v.ddp)+'</td>'+
      '<td>'+(cagr/v.ddp).toFixed(2)+'</td>'+
      '<td>'+pct((v.oos.final/DATA.initial)**(1/4.9)-1)+'</td><td>'+pct(v.oos.ddp)+'</td>';
    tb.appendChild(row);
  });

  const sb=document.querySelector("#table-sweep tbody");
  DATA.sweep.forEach(function(r){
    const cagr=(r.final/DATA.initial)**(1/11.74)-1;
    sb.innerHTML+='<tr><th scope="row">'+r.label+'</th><td>'+r.rounds+'</td><td>'+fmt(r.final)+'</td>'+
      '<td>'+pct(cagr)+'</td><td>'+pct(r.ddp)+'</td><td>'+(cagr/r.ddp).toFixed(2)+'</td>'+
      '<td>'+pct((r.oos_final/DATA.initial)**(1/4.9)-1)+'</td><td>'+pct(r.oos_ddp)+'</td></tr>';
  });

  const lg=document.getElementById("legend");
  DATA.series.forEach(function(s){
    const sp=document.createElement("span");
    sp.innerHTML='<i style="background:'+s.color+'"></i>'+s.name;
    lg.appendChild(sp);
  });
  chart(document.getElementById("chart"), DATA.series, DATA.labels);
  document.getElementById("cap").textContent =
    "灰线是基线；橙色 PB<60% 全程参与、回撤明显更浅；绿色 PE<50% 在 2024-04 之后停止开仓，曲线走平。";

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

COLORS = {"基线 V2+": "#64748b", "PB 分位 < 60%": "#b45309", "PB 分位 < 50%": "#0f766e",
          "PE 分位 < 50%": "#2e7d32", "PE 分位 < 40%": "#1f6f8b"}


def main():
    d = json.load(open(os.path.join(OUT, "v2p_report.json"), encoding="utf-8"))
    sweep = json.load(open(os.path.join(OUT, "v2p_sweep.json"), encoding="utf-8"))
    order = ["基线 V2+", "PB 分位 < 60%", "PB 分位 < 50%", "PE 分位 < 50%", "PE 分位 < 40%"]
    series = []
    for name in order:
        v = d["variants"][name]
        series.append({"name": name, "color": COLORS[name], "points": v["equity"]})
    rows = []
    for key, label in [("pb0.3", "PB 分位 < 30%"), ("pb0.4", "PB 分位 < 40%"), ("pb0.5", "PB 分位 < 50%"),
                       ("pb0.6", "PB 分位 < 60%"), ("pb0.7", "PB 分位 < 70%"),
                       ("pe0.3", "PE 分位 < 30%"), ("pe0.4", "PE 分位 < 40%"), ("pe0.5", "PE 分位 < 50%"),
                       ("pe0.6", "PE 分位 < 60%"), ("pe0.7", "PE 分位 < 70%")]:
        s = sweep[key]
        rows.append({"label": label, "rounds": s["full"]["rounds"], "final": s["full"]["final"],
                     "ddp": s["full"]["ddp"], "oos_final": s["oos"]["final"], "oos_ddp": s["oos"]["ddp"]})
    payload = {"variants": d["variants"], "order": order, "series": series,
               "labels": d["labels"], "sweep": rows, "initial": 300000.0}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "v2p_optimize.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
