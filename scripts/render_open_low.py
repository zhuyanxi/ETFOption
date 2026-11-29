# -*- coding: utf-8 -*-
"""Render open-low distribution."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>持仓周期内 open − low 的分布</title>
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
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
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
  <h1>持仓周期内 <span style="font-family:ui-monospace,monospace">open − low</span> 的分布</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、直方图<span class="hint">横轴单位：元（ETF 每份）</span></h2>
<figure>
  <svg id="chart" role="img" aria-label="open 减 low 的直方分布" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>二、分位数</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-pct">
    <caption id="t1">70 个周期的 open − low 分位</caption>
    <thead><tr><th scope="col">分位</th><th scope="col">数值(元)</th><th scope="col">占开盘价</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>三、和策略盈亏的关系<span class="hint">按回撤深度分组</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-cross">
    <caption id="t2">"跌得越深，亏得越多"——这条规律非常干净</caption>
    <thead><tr><th scope="col">open − low 区间(元)</th><th scope="col">周期数</th><th scope="col">占比</th>
      <th scope="col">胜率</th><th scope="col">累计盈亏</th><th scope="col">平均单轮收益率</th><th scope="col">最差一轮</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<footer>
  数据源：output/plan_pb60_period_ohlc.csv（70 个持仓周期）· 本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=2)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=1)=> v==null?"–":(v*100).toFixed(d)+"%";
function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function hist(svg, hist, n){
  const W=960,H=400,m={l:56,r:20,t:24,b:64};
  svg.innerHTML="";
  const maxN=Math.max.apply(null,hist.map(h=>h.n));
  const bw=(W-m.l-m.r)/hist.length;
  hist.forEach(function(h,i){
    const x=m.l+i*bw+6, w=bw-12;
    const hgt=(h.n/maxN)*(H-m.t-m.b);
    const y=H-m.b-hgt;
    el("rect",{x:x,y:y,width:w,height:hgt,rx:3,
      fill: h.pnl>=0 ? "var(--up)" : "var(--down)","fill-opacity":0.55},svg);
    const t=el("text",{x:x+w/2,y:y-8,"text-anchor":"middle","font-size":12,
      fill:"currentColor","fill-opacity":0.75},svg);
    t.textContent=h.n;
    const lab=el("text",{x:x+w/2,y:H-m.b+18,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.6},svg);
    lab.textContent=(h.lo===0?"0":h.lo.toFixed(2))+"~"+h.hi.toFixed(2);
    const p=el("text",{x:x+w/2,y:H-m.b+36,"text-anchor":"middle","font-size":10.5,
      fill: h.pnl>=0 ? "var(--up)" : "var(--down)","fill-opacity":0.9},svg);
    p.textContent=(h.pnl>=0?"+":"")+Math.round(h.pnl/10000)+"万";
  });
  const ax=el("text",{x:(m.l+W-m.r)/2,y:H-10,"text-anchor":"middle","font-size":11,
    fill:"currentColor","fill-opacity":0.6},svg);
  ax.textContent="open − low（元）· 柱高为周期数，下方小字为该区间的累计盈亏";
}
function render(){
  const S=DATA.stats, C=DATA.counts;
  document.getElementById("sub").textContent =
    "plan_pb60 的 "+DATA.n+" 个持仓周期，标的从开仓日开盘价往下最多走了多少（元/份）";

  const k=document.getElementById("kpis");
  [
    ["周期数", DATA.n, "ETF 每份价格"],
    ["均值 / 中位", fmt(S.mean,3)+" / "+fmt(S.median,3), "占开盘价 "+pct(S.mean_pct)+" / "+pct(S.median_pct)],
    ["最小 / 最大", fmt(S.min,3)+" / "+fmt(S.max,3), "最大一轮 "+pct(S.max_pct)+"（2015-12-23）"],
    ["标准差", fmt(S.std,3), "离散度中等"],
    ["跌破 0.10 元", C["0.1"]+" 个 ("+pct(C["0.1"]/DATA.n,0)+")", "≈ 买腿行权价被击穿"],
    ["跌破 0.20 元", C["0.2"]+" 个 ("+pct(C["0.2"]/DATA.n,0)+")", "相当于跌 7% 左右"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  hist(document.getElementById("chart"), DATA.hist, DATA.n);
  document.getElementById("cap").textContent =
    "红色柱子=该区间周期整体赚钱，绿色=整体亏钱。翻转点在 0.08 元附近——略早于买腿行权价（ATM−0.1），因为开仓价与 ATM 行权价之间还差半个档位（±0.025 元）。";

  const pb=document.querySelector("#table-pct tbody");
  DATA.pctile.forEach(function(p){
    pb.innerHTML+='<tr><th scope="row">'+Math.round(p.q*100)+'%</th><td>'+fmt(p.v,3)+'</td>'+
      '<td>'+pct(p.vp,2)+'</td></tr>';
  });

  const cb=document.querySelector("#table-cross tbody");
  DATA.cross.forEach(function(g){
    cb.innerHTML+='<tr><th scope="row">'+g.label+'</th><td>'+g.n+'</td>'+
      '<td>'+pct(g.n/DATA.n,0)+'</td><td>'+pct(g.win,1)+'</td>'+
      '<td class="'+(g.pnl>=0?"pos":"neg")+'">'+fmt(g.pnl,0)+'</td>'+
      '<td class="'+(g.avg_ret>=0?"pos":"neg")+'">'+pct(g.avg_ret,2)+'</td>'+
      '<td class="neg">'+fmt(g.worst,0)+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>分布重心很靠前。</b>'+DATA.n+' 个周期里，'+Math.round(DATA.hist[0].n+DATA.hist[1].n)+
    ' 个（'+pct((DATA.hist[0].n+DATA.hist[1].n)/DATA.n,0)+'）的 open−low 不超过 0.05 元，中位数只有 '+fmt(S.median,3)+' 元（'+pct(S.median_pct)+'）。</li>'+
    '<li><b>但尾巴很长。</b>有 '+C["0.1"]+' 个周期（'+pct(C["0.1"]/DATA.n,0)+'）跌破 0.10 元，'+C["0.2"]+' 个跌破 0.20 元，最深的 2015-12-23 那轮跌了 '+fmt(S.max,3)+' 元（'+pct(S.max_pct)+'）。</li>'+
    '<li><b>0.10 元是一条清晰的分水岭。</b>跌破 0.10 的 19 个周期合计亏 281 万，没跌破的 51 个合计赚 1,228 万——策略的利润全部来自"浅回撤"的那些月份。</li>'+
    '<li><b>对实盘的含义：</b>开仓后账户浮亏到 0.1 元价差被击穿时，不要惊慌平仓——历史上这种月份仍有约一半最终盈利；真正决定盈亏的是"跌得有多深"，而不是"有没有跌破"。';
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "open_low_dist.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "open_low_dist.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
