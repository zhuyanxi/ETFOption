# -*- coding: utf-8 -*-
"""Render the margin-cap sweep report."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>保证金占用比例扫描：10% ~ 50%</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--focus:#1d4ed8;--radius:10px;
        --c10:#64748b;--c20:#2e7d32;--c30:#1f6f8b;--c40:#b45309;--c50:#b91c1c}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--focus:#93c5fd;
          --c10:#94a3b8;--c20:#4ade80;--c30:#6fc3d9;--c40:#f0a868;--c50:#ff8a8a}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--up);
    border-radius:var(--radius);padding:14px 18px;margin-top:18px}
  .banner b{color:var(--up)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:16px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}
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
  tr.off td,tr.off th{color:var(--ink-2)}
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
  <h1>保证金占用比例扫描 · 10% ~ 50%</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>初始 3,000 元<span class="hint">你原来的口径</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t3-h" tabindex="0">
  <table id="table-3k">
    <caption id="t3-h">3,000 元本金下，比例低于 40% 时连 1 组（1,000 元保证金）都开不出来</caption>
    <thead><tr><th scope="col">占用上限</th><th scope="col">可开组数(首轮)</th><th scope="col">期末资金</th>
      <th scope="col">总收益率</th><th scope="col">年化</th><th scope="col">最大回撤(%)</th>
      <th scope="col">最大回撤(元)</th><th scope="col">平均手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>初始 30,000 元<span class="hint">同样比例下五个档位都能开仓</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t30-h" tabindex="0">
  <table id="table-30k">
    <caption id="t30-h">比例越高，收益越高，回撤也越大；收益/回撤基本是一个常数</caption>
    <thead><tr><th scope="col">占用上限</th><th scope="col">首轮组数</th><th scope="col">期末资金</th>
      <th scope="col">总收益率</th><th scope="col">年化</th><th scope="col">最大回撤(%)</th>
      <th scope="col">最大回撤(元)</th><th scope="col">平均/最大手数</th><th scope="col">年化/回撤</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>资金曲线<span class="hint">初始 30,000 元，对数坐标</span></h2>
<figure>
  <div class="legend" id="legend"></div>
  <svg id="chart-equity" role="img" aria-label="不同保证金占用比例下的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap-equity"></figcaption>
</figure>

<h2>收益 vs 回撤<span class="hint">每一个点是一个比例档位</span></h2>
<figure>
  <svg id="chart-scatter" role="img" aria-label="年化收益与最大回撤的关系" viewBox="0 0 960 340"></svg>
  <figcaption>横轴最大回撤（%），纵轴年化收益（%）。整条线近似一条过原点的直线——放大比例只是按比例放大风险与收益，并没有提高效率。</figcaption>
</figure>

<h2>V2+ 同口径（初始 30,000 元）</h2>
<div class="table-wrapper" role="region" aria-labelledby="t2p-h" tabindex="0">
  <table id="table-v2p">
    <caption id="t2p-h">加了权利金过滤后的版本，在高比例下略强、低比例下略弱</caption>
    <thead><tr><th scope="col">占用上限</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤(%)</th><th scope="col">年化/回撤</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>结论</h2>
<div class="note">
  <ol>
    <li><b>3,000 元本金只支持 40% 和 50%。</b>10% 只有 300 元、20% 600 元、30% 900 元，都不够 1 组 1,000 元保证金——这三档在整个回测期一笔都开不出来，资金永远是 3,000 元。要么提高本金（≥ 4,000 元才有 40% 这一档），要么把"至少 1 组"作为例外规则。</li>
    <li><b>比例决定杠杆，不改变效率。</b>30,000 元本金下，10% → 年化 7.5%、回撤 13.1%；50% → 年化 32.0%、回撤 59.9%。年化/回撤始终在 0.53~0.57 之间，说明这套策略的风险效率是固定的，选择比例只取决于你能承受多大回撤。</li>
    <li><b>收益增长比杠杆增长略慢。</b>50% 的杠杆是 10% 的 5 倍，但年化只有 4.3 倍（32.0% vs 7.5%）——高杠杆的波动拖累（volatility drag）吃掉了边际收益，这也是为什么比例越高、性价比越低。</li>
    <li><b>回撤的绝对金额随资金增长非常吓人。</b>30,000 元本金、50% 比例时，最大回撤 349,143 元，而期末资金 778,156 元——相当于从峰值回吐 60%。实盘很难拿得住。</li>
    <li><b>没算手续费。</b>按 2 元/张/边，每轮 4 笔 × 手数；比例越高、手数越多，费用吃掉越多（前一份报告里 50% 口径从 58,580 掉到 23,438）。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 策略 V2（到期前 6 个交易日平仓）· 未计手续费 ·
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
function equityChart(svg, series, labels){
  const W=960,H=400,m={l:74,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(function(s){s.points.forEach(function(p){all.push(p[1]);});});
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.92), hi=Math.log10(maxV*1.08);
  const y=function(v){return H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  logTicks(minV,maxV).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":0.12,"stroke-width":1},svg);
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
    el("path",{d:d,fill:"none",stroke:s.color,"stroke-width":1.9,
      "stroke-linejoin":"round","stroke-linecap":"round"},svg);
  });
}
function scatterChart(svg, pts){
  const W=960,H=340,m={l:66,r:30,t:20,b:44};
  svg.innerHTML="";
  const xs=pts.map(function(p){return p.dd;}), ys=pts.map(function(p){return p.cagr;});
  const xMax=Math.max.apply(null,xs)*1.15, yMax=Math.max.apply(null,ys)*1.15;
  const x=function(v){return m.l+v/xMax*(W-m.l-m.r);};
  const y=function(v){return H-m.b-v/yMax*(H-m.t-m.b);};
  const xt=[0,0.1,0.2,0.3,0.4,0.5,0.6].filter(function(v){return v<=xMax;});
  const yt=[0,0.1,0.2,0.3,0.4].filter(function(v){return v<=yMax;});
  xt.forEach(function(t){
    el("line",{x1:x(t),x2:x(t),y1:m.t,y2:H-m.b,stroke:"currentColor","stroke-opacity":0.1,"stroke-width":1},svg);
    const tx=el("text",{x:x(t),y:H-m.b+18,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(t*100).toFixed(0)+"%";
  });
  yt.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.1,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(t*100).toFixed(0)+"%";
  });
  const ax=el("text",{x:(m.l+W-m.r)/2,y:H-6,"text-anchor":"middle","font-size":11.5,
    fill:"currentColor","fill-opacity":0.65},svg);
  ax.textContent="最大回撤";
  const ay=el("text",{x:m.l-40,y:H/2,"text-anchor":"middle","font-size":11.5,
    fill:"currentColor","fill-opacity":0.65,transform:"rotate(-90 "+(m.l-40)+" "+H/2+")"},svg);
  ay.textContent="年化收益";
  pts.forEach(function(p){
    el("circle",{cx:x(p.dd),cy:y(p.cagr),r:6,fill:p.color,stroke:"var(--panel)","stroke-width":2},svg);
    const tx=el("text",{x:x(p.dd)+10,y:y(p.cagr)-10,"font-size":11.5,
      fill:"currentColor","fill-opacity":0.8},svg);
    tx.textContent=(p.cap*100).toFixed(0)+"%";
  });
}
function render(){
  const S=DATA.series;
  document.getElementById("sub").textContent =
    "策略 V2（到期前 6 个交易日平仓）· 每组保证金 1,000 元 · 组数 = ⌊比例 × 资金 ÷ 1,000⌋ · "+
    DATA.meta.start+" ~ "+DATA.meta.end+" · 未计手续费";

  document.getElementById("banner").innerHTML =
    "<b>先说结论：3,000 元本金下 10% / 20% / 30% 这三档一笔都开不出来。</b>"+
    "3,000 元的 10% 是 300 元、20% 是 600 元、30% 是 900 元，都低于 1 组所需的 1,000 元保证金——"+
    "整个回测期资金原地不动。所以下面同时给出 30,000 元本金的对照，五档才都有意义。";

  const t3=document.querySelector("#table-3k tbody");
  DATA.runs3k.forEach(function(r){
    const off=r.traded===0;
    t3.innerHTML+='<tr class="'+(off?"off":"")+'"><th scope="row">'+(r.cap*100).toFixed(0)+'%</th>'+
      '<td>'+(off?"0（资金不足）":r.first_lots)+'</td>'+
      '<td>'+fmt(r.final)+'</td>'+
      '<td class="'+(r.ret>0?"pos":"")+'">'+pct(r.ret)+'</td>'+
      '<td>'+pct(r.cagr)+'</td><td>'+pct(r.dd_pct)+'</td><td>'+fmt(r.dd)+'</td>'+
      '<td>'+(off?"–":r.lots_avg.toFixed(1))+'</td></tr>';
  });

  const t30=document.querySelector("#table-30k tbody");
  DATA.runs30k.forEach(function(r){
    t30.innerHTML+='<tr><th scope="row">'+(r.cap*100).toFixed(0)+'%</th>'+
      '<td>'+r.first_lots+'</td><td>'+fmt(r.final)+'</td>'+
      '<td class="pos">'+pct(r.ret)+'</td><td>'+pct(r.cagr)+'</td>'+
      '<td>'+pct(r.dd_pct)+'</td><td>'+fmt(r.dd)+'</td>'+
      '<td>'+r.lots_avg.toFixed(1)+" / "+r.lots_max+'</td>'+
      '<td>'+(r.cagr/r.dd_pct).toFixed(2)+'</td></tr>';
  });

  const tp=document.querySelector("#table-v2p tbody");
  DATA.runsV2P.forEach(function(r){
    tp.innerHTML+='<tr><th scope="row">'+(r.cap*100).toFixed(0)+'%</th><td>'+fmt(r.final)+'</td>'+
      '<td>'+pct(r.cagr)+'</td><td>'+pct(r.dd_pct)+'</td>'+
      '<td>'+(r.cagr/r.dd_pct).toFixed(2)+'</td></tr>';
  });

  const lg=document.getElementById("legend");
  S.forEach(function(s){
    const sp=document.createElement("span");
    sp.innerHTML='<i style="background:'+s.color+'"></i>'+s.label;
    lg.appendChild(sp);
  });
  equityChart(document.getElementById("chart-equity"),
    S.map(function(s){return {color:s.color, points:s.equity};}), DATA.labels);
  document.getElementById("cap-equity").textContent =
    "初始 30,000 元，期末从 70,243（10%）到 778,156（50%）；纵轴对数坐标。";

  scatterChart(document.getElementById("chart-scatter"),
    S.map(function(s,i){return {cap:s.cap, dd:s.dd_pct, cagr:s.cagr, color:s.color};}));

  document.querySelectorAll("table").forEach(function(t){
    const heads=[].slice.call(t.querySelectorAll("thead th")).map(function(th){return th.textContent.trim();});
    t.querySelectorAll("tbody tr").forEach(function(tr){
      [].slice.call(tr.children).forEach(function(c,i){c.setAttribute("data-h",heads[i]||"");
        c.style.setProperty("--label",JSON.stringify(heads[i]||""));});
    });
  });
}
render();
</script>
</body>
</html>
"""

COLORS = ["var(--c10)", "var(--c20)", "var(--c30)", "var(--c40)", "var(--c50)"]


def main():
    d = json.load(open(os.path.join(OUT, "capital_sweep.json"), encoding="utf-8"))
    caps = d["caps"]

    def pick(init, cap, key="v2"):
        return d["runs"]["%s_%d_%02d" % (key, int(init), int(cap * 100))]["stats"]

    def row(init, cap, key="v2"):
        s = pick(init, cap, key)
        rows = d["runs"]["%s_%d_%02d" % (key, int(init), int(cap * 100))]["rows"]
        first_lots = rows[0]["lots"] if rows else 0
        return {"cap": cap, "final": s["final"], "ret": s["total_return"], "cagr": s["cagr"],
                "dd": s["max_dd"], "dd_pct": s["max_dd_pct"], "lots_avg": s["lots_avg"],
                "lots_max": s["lots_max"], "traded": s["traded"], "first_lots": first_lots}

    runs3k = [row(3000, c) for c in caps]
    runs30k = [row(30000, c) for c in caps]
    runsV2P = [row(30000, c, "v2p") for c in caps]

    series = []
    for i, c in enumerate(caps):
        s = pick(30000, c)
        eq = d["runs"]["v2_%d_%02d" % (30000, int(c * 100))]["equity"]
        series.append({"cap": c, "color": COLORS[i], "label": "%d%% 占用" % (c * 100),
                       "equity": eq, "cagr": s["cagr"], "dd_pct": s["max_dd_pct"]})
    labels = [p[0] for p in series[0]["equity"]]

    payload = {
        "meta": {"start": d["start"], "end": d["end"]},
        "runs3k": runs3k, "runs30k": runs30k, "runsV2P": runsV2P,
        "series": series, "labels": labels,
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "margin_cap_sweep.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
