# -*- coding: utf-8 -*-
"""Render per-period ETF OHLC stats."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>每个持仓周期 · 上证50ETF 的 OHLC</title>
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
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:620px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  .no-cap{max-block-size:none}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12.5px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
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
  <h1>每个持仓周期 · 上证50ETF 的 OHLC</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、明细<span class="hint">open = 开仓日开盘，high/low = 区间内最高/最低，close = 平仓日收盘</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-period">
    <caption id="t1">共 <span id="n-period"></span> 个持仓周期，按开仓日排序</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">open</th><th scope="col">high</th><th scope="col">low</th><th scope="col">close</th>
      <th scope="col">涨跌幅</th><th scope="col">振幅</th><th scope="col">策略盈亏</th><th scope="col">策略收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、标的涨跌 vs 策略盈亏</h2>
<figure>
  <svg id="chart" role="img" aria-label="标的涨跌幅与策略收益率散点" viewBox="0 0 960 420"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、汇总</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<footer>
  数据源：510050_options.sqlite（etf_daily 原始未复权价）· 周期划分与 plan_pb60 一致（到期日开仓、到期前第 6 个交易日平仓）·
  本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=3)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=2)=> v==null?"–":(v*100).toFixed(d)+"%";
function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function scatter(svg, pts){
  const W=960,H=420,m={l:72,r:24,t:20,b:44};
  svg.innerHTML="";
  const xs=pts.map(p=>p.x), ys=pts.map(p=>p.y);
  const xMin=Math.min.apply(null,xs), xMax=Math.max.apply(null,xs);
  const yMin=Math.min.apply(null,ys), yMax=Math.max.apply(null,ys);
  const pad=0.03;
  const x=v=>m.l+(v-xMin+pad)/(xMax-xMin+2*pad)*(W-m.l-m.r);
  const y=v=>H-m.b-(v-yMin+pad)/(yMax-yMin+2*pad)*(H-m.t-m.b);
  // 零线
  [0].forEach(function(v){
    if(v>=xMin&&v<=xMax) el("line",{x1:x(v),x2:x(v),y1:m.t,y2:H-m.b,stroke:"currentColor","stroke-opacity":0.25,"stroke-dasharray":"4 4"},svg);
    if(v>=yMin&&v<=yMax) el("line",{x1:m.l,x2:W-m.r,y1:y(v),y2:y(v),stroke:"currentColor","stroke-opacity":0.25,"stroke-dasharray":"4 4"},svg);
  });
  // 网格
  for(let i=0;i<=4;i++){
    const vx=xMin+(xMax-xMin)*i/4;
    const tx=el("text",{x:x(vx),y:H-m.b+18,"text-anchor":"middle","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(vx*100).toFixed(0)+"%";
    const vy=yMin+(yMax-yMin)*i/4;
    const ty=el("text",{x:m.l-8,y:y(vy)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    ty.textContent=(vy*100).toFixed(0)+"%";
  }
  const ax=el("text",{x:(m.l+W-m.r)/2,y:H-6,"text-anchor":"middle","font-size":11.5,
    fill:"currentColor","fill-opacity":0.65},svg);
  ax.textContent="上证50ETF 区间涨跌幅";
  const ay=el("text",{x:m.l-46,y:H/2,"text-anchor":"middle","font-size":11.5,
    fill:"currentColor","fill-opacity":0.65,transform:"rotate(-90 "+(m.l-46)+" "+H/2+")"},svg);
  ay.textContent="策略单轮收益率";
  pts.forEach(function(p){
    el("circle",{cx:x(p.x),cy:y(p.y),r:4.2,fill:p.y>=0?"var(--up)":"var(--down)",
      "fill-opacity":0.75,stroke:"var(--panel)","stroke-width":1},svg);
  });
}
function render(){
  const P=DATA.period, S=DATA.stats;
  document.getElementById("sub").textContent =
    "plan_pb60 策略（PB<60% 闸门、50% 保证金）的 "+P.length+" 个持仓周期，标的 510050 的区间 OHLC";

  const k=document.getElementById("kpis");
  [
    ["周期数", P.length, "平均持有 "+S.days_mean.toFixed(0)+" 个交易日"],
    ["区间平均涨跌", pct(S.ret_mean), "中位 "+pct(S.ret_median)],
    ["区间平均振幅", pct(S.amp_mean), "最高 "+pct(S.amp_max)],
    ["上涨 / 下跌周期", S.up_n+" / "+S.down_n, "涨跌比 "+ (S.up_n/S.down_n).toFixed(2)],
    ["上涨周期累计盈亏", fmt(S.up_pnl,0), "胜率 "+pct(S.up_win,1)],
    ["下跌周期累计盈亏", fmt(S.down_pnl,0), "胜率 "+pct(S.down_win,1)],
    ["涨跌与盈亏相关", S.corr.toFixed(2), "标的涨跌解释力有限"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#table-period tbody");
  P.forEach(function(p){
    tb.innerHTML+='<tr><th scope="row">'+p["轮次"]+'</th><td>'+p["开仓日"]+'</td><td>'+p["平仓日"]+'</td>'+
      '<td>'+p.open.toFixed(3)+'</td><td>'+p.high.toFixed(3)+'</td><td>'+p.low.toFixed(3)+'</td>'+
      '<td>'+p.close.toFixed(3)+'</td>'+
      '<td class="'+(p["涨跌幅"]>=0?"pos":"neg")+'">'+pct(p["涨跌幅"])+'</td>'+
      '<td>'+pct(p["振幅"])+'</td>'+
      '<td class="'+(p["策略盈亏"]>=0?"pos":"neg")+'">'+fmt(Math.round(p["策略盈亏"]),0)+'</td>'+
      '<td class="'+(p["策略收益率"]>=0?"pos":"neg")+'">'+pct(p["策略收益率"])+'</td></tr>';
  });
  document.getElementById("n-period").textContent=P.length;

  scatter(document.getElementById("chart"),
    P.map(p=>({x:p["涨跌幅"], y:p["策略收益率"]})));

  const best=S.best, worst=S.worst;
  document.getElementById("cap").textContent =
    "每个点是一个持仓周期。标的涨跌幅与策略收益率呈明显的「折线」关系：跌破 0 后续随标的线性亏损，涨过 0 后收益逐步封顶（价差宽度 + 权利金限制）。";

  document.getElementById("notes").innerHTML =
    '<li><b>区间涨跌</b>：70 个周期平均 '+pct(S.ret_mean)+'、中位 '+pct(S.ret_median)+
    '，最大 '+pct(ret_abs(best))+'（'+best["开仓日"]+'）、最小 '+pct(-ret_abs(worst))+'（'+worst["开仓日"]+'）。</li>'+
    '<li><b>振幅</b>：平均 '+pct(S.amp_mean)+'（高低点差 / 开盘价），最大 '+pct(S.amp_max)+'。价差宽度只有 0.1 元（约 3%~4%），远小于平均振幅，所以大部分周期都会经历"一度浮亏"。</li>'+
    '<li><b>涨跌与盈亏</b>：43 个上涨周期累计 '+fmt(S.up_pnl,0)+' 元，27 个下跌周期累计 '+fmt(S.down_pnl,0)+
    ' 元；相关系数 '+S.corr.toFixed(2)+'。标的涨跌能解释一半左右的盈亏，剩下的是权利金和时间价值。</li>'+
    '<li><b>盈亏结构</b>：涨的时候收益被 0.1 元宽度封顶（区间收益 +10%~23%），跌的时候朝满仓亏损走（最差一轮 −31%）；70 轮里赢了 '+
    Math.round(DATA.win*DATA.period.length)+' 轮（'+pct(DATA.win,1)+'），靠胜率而非赔率赚钱。</li>';

  document.querySelectorAll("table").forEach(function(t){
    const heads=[].slice.call(t.querySelectorAll("thead th")).map(function(th){return th.textContent.trim();});
    t.querySelectorAll("tbody tr").forEach(function(tr){
      [].slice.call(tr.children).forEach(function(c,i){c.style.setProperty("--label",JSON.stringify(heads[i]||""));});
    });
  });
}
function ret_abs(p){ return Math.abs(p["涨跌幅"]); }
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "plan_pb60_period_ohlc.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "plan_pb60_period_ohlc.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
