# -*- coding: utf-8 -*-
"""Render the iron-butterfly backtest report."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
FRACS = [10, 20, 30, 40, 50, 60, 70, 80]
COLORS = ["#64748b", "#2e7d32", "#1f6f8b", "#0f766e", "#b45309", "#b91c1c", "#7c3aed", "#be123c"]

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>铁蝶式（Iron Butterfly）回测：保证金 10%~80%</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .rules{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin-top:18px}
  .rules div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .rules b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:14px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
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
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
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
  <h1>铁蝶式（Iron Butterfly）· 保证金比例 10% ~ 80%</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="rules">
  <div><b>一组（4 张）</b><span>卖 ATM PUT + 买 ATM−0.1 PUT + 卖 ATM CALL + 买 ATM+0.1 CALL</span></div>
  <div><b>保证金</b><span>2,000 元/组（标的风险 1,000 元 − 权利金）</span></div>
  <div><b>节奏</b><span>开最近合约 → 到期前 6 个交易日平仓 → 随即开下月</span></div>
  <div><b>本金 / 费率</b><span>300,000 元 · 2.5 元/张/边（一组 8 笔 = 20 元/轮）</span></div>
</div>

<h2>八个档位的结果</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t-h" tabindex="0">
  <table id="table-main">
    <caption id="t-h">同一策略，只改保证金占用比例</caption>
    <thead><tr><th scope="col">保证金占用</th><th scope="col">首轮组数</th><th scope="col">期末资金</th>
      <th scope="col">总收益</th><th scope="col">年化</th><th scope="col">最大回撤</th>
      <th scope="col">最大回撤%</th><th scope="col">年化/回撤</th><th scope="col">最大手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>资金曲线<span class="hint">对数坐标</span></h2>
<figure>
  <div class="legend" id="legend"></div>
  <svg id="chart" role="img" aria-label="八个保证金比例下的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>收益 vs 回撤<span class="hint">每个点是一个档位</span></h2>
<figure>
  <svg id="chart2" role="img" aria-label="年化收益与最大回撤的关系" viewBox="0 0 960 320"></svg>
  <figcaption>几乎是一条直线：加保证金只放大波动，不提高效率。斜率大约 0.1——每多 10 个点的回撤，只换来 1 个点的年化。</figcaption>
</figure>

<h2>为什么收益这么低</h2>
<div class="note">
  <ol>
    <li><b>权利金几乎等于平仓成本。</b>10% 档（约 15 组）平均每轮收 11,368 元权利金，6 个交易日后平仓的平均成本 10,759 元——只留下 609 元（约 40 元/组），再扣 309 元手续费，净剩 300 元。蝶式的钱要在最后一周的时间价值里赚，提前 6 天平仓基本吃不到。</li>
    <li><b>胜率不低，但赢小输大。</b>58.2% 的月份赚钱，赢的时候只是把权利金赚回一部分，输的时候一次亏到接近满仓（1,000 元/组 − 权利金）。58 个亏损月里有 41 个平仓成本超过满仓亏损的 80%。</li>
    <li><b>加杠杆只是线性放大。</b>10% → 80% 保证金，年化从 1.1% 涨到 6.8%，最大回撤从 9.7% 涨到 64.6%，比值始终在 0.10~0.11。想靠提高仓位赚钱，等于接受 65% 的回撤换 6.8% 的年化。</li>
    <li><b>和之前的 V2 计划比：</b>V2（30% 保证金）年化 15.8%、回撤 40.9%；蝶式就算开到 80% 保证金，年化也只有 6.8%、回撤 64.6%。同样风险预算下差 3 倍以上。</li>
    <li><b>平仓时点非常敏感。</b>同一策略在 30% 保证金下，到期前 6 天平仓 → 期末 43.7 万；4 天 → 33.8 万；2 天 → 14.9 万；到期平仓 → 35.0 万。结果在 15 万~44 万之间跳，说明策略本身的边际很薄，收益主要来自时点运气而不是稳定的波动率溢价。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 铁蝶式 4 腿 · 保证金 2,000/组 · 手续费 2.5 元/张/边 ·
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
  const lo=Math.log10(minV*0.92), hi=Math.log10(maxV*1.06);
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
    el("path",{d:d,fill:"none",stroke:s.color,"stroke-width":1.4,"stroke-opacity":0.9,"stroke-linejoin":"round"},svg);
  });
}
function scatter(svg, pts){
  const W=960,H=320,m={l:66,r:30,t:20,b:44};
  svg.innerHTML="";
  const xs=pts.map(function(p){return p.dd;}), ys=pts.map(function(p){return p.cagr;});
  const xMax=Math.max.apply(null,xs)*1.15, yMax=Math.max.apply(null,ys)*1.3;
  const x=function(v){return m.l+v/xMax*(W-m.l-m.r);};
  const y=function(v){return H-m.b-v/yMax*(H-m.t-m.b);};
  [0,0.2,0.4,0.6,0.8].filter(function(v){return v<=xMax;}).forEach(function(t){
    el("line",{x1:x(t),x2:x(t),y1:m.t,y2:H-m.b,stroke:"currentColor","stroke-opacity":0.1,"stroke-width":1},svg);
    const tx=el("text",{x:x(t),y:H-m.b+18,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(t*100).toFixed(0)+"%";
  });
  [0,0.02,0.04,0.06,0.08].filter(function(v){return v<=yMax;}).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.1,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(t*100).toFixed(0)+"%";
  });
  pts.forEach(function(p){
    el("circle",{cx:x(p.dd),cy:y(p.cagr),r:6,fill:p.color,stroke:"var(--panel)","stroke-width":2},svg);
    const tx=el("text",{x:x(p.dd)+9,y:y(p.cagr)+4,"font-size":11,
      fill:"currentColor","fill-opacity":0.75},svg);
    tx.textContent=p.frac+"%";
  });
}
function render(){
  const R=DATA.runs;
  document.getElementById("sub").textContent =
    "300,000 元 · 铁蝶式 4 腿 · 保证金 2,000/组 · 开最近合约、到期前 6 个交易日平仓、随即开下月 · " +
    "手续费 2.5 元/张/边";

  const tb=document.querySelector("#table-main tbody");
  R.forEach(function(r){
    tb.innerHTML+='<tr><th scope="row">'+r.frac+'%</th><td>'+r.first_lots+'</td><td>'+fmt(r.final)+'</td>'+
      '<td class="'+(r.total>=0?"pos":"neg")+'">'+pct(r.total)+'</td><td>'+pct(r.cagr,2)+'</td>'+
      '<td>'+fmt(r.max_dd)+'</td><td>'+pct(r.dd_pct)+'</td>'+
      '<td>'+(r.cagr/r.dd_pct).toFixed(2)+'</td><td>'+r.max_lots+'</td></tr>';
  });

  const lg=document.getElementById("legend");
  R.forEach(function(r){
    const sp=document.createElement("span");
    sp.innerHTML='<i style="background:'+r.color+'"></i>'+r.frac+"% 保证金";
    lg.appendChild(sp);
  });
  chart(document.getElementById("chart"),
    R.map(function(r){return {color:r.color, points:r.equity};}), DATA.labels);
  document.getElementById("cap").textContent =
    "八条线在前期几乎重合，2015 年下半年后随杠杆放大差距；80% 档的期末资金最高（"+fmt(R[7].final)+
    "），但中途回撤也最深（"+pct(R[7].dd_pct)+"）。";

  scatter(document.getElementById("chart2"),
    R.map(function(r){return {frac:r.frac, dd:r.dd_pct, cagr:r.cagr, color:r.color};}));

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
    d = json.load(open(os.path.join(OUT, "butterfly.json"), encoding="utf-8"))
    runs = d["runs"]
    out = []
    labels = None
    for i, f in enumerate(FRACS):
        r = runs["%02d" % f]
        eq = r["equity"]
        peak, dd, ddp = 0, 0, 0
        for _, v in eq:
            peak = max(peak, v)
            dd = max(dd, peak - v)
            if peak > 0:
                ddp = max(ddp, (peak - v) / peak)
        cagr = (r["final"] / d["initial"]) ** (1 / 11.74) - 1
        ms = [x for x in r["rows"] if not x["skipped"]]
        out.append({
            "frac": f, "color": COLORS[i],
            "final": r["final"], "total": r["final"] / d["initial"] - 1, "cagr": cagr,
            "max_dd": dd, "dd_pct": ddp, "max_lots": r["max_lots"],
            "first_lots": int(f / 100 * d["initial"] // d["margin"]),
            "win_rate": r["win_rate"], "equity": eq,
        })
        if labels is None:
            labels = [p[0] for p in eq]
    payload = {"runs": out, "labels": labels}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "butterfly_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
