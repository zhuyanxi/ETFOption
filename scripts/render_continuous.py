# -*- coding: utf-8 -*-
"""Render 连续持仓版 报告."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>平仓即开仓（连续持仓）vs 等到期日</title>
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
  <h1>平仓即开仓 vs 等到下一个到期日</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、结果对比<span class="hint">30 万本金，50% 保证金，闸门完全相同</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">只改一件事：到期前第 6 个交易日平仓后，是等到下一个到期日再开仓，还是当天就开下个月</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">持仓天数</th><th scope="col">平均持有</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th>
      <th scope="col">年化/回撤</th><th scope="col">最大手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>等到期日（现有 plan_pb60）</span>
                      <span><i style="background:#b45309"></i>平仓即开仓（连续持仓）</span></div>
  <svg id="chart" role="img" aria-label="资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、逐年盈亏<span class="hint">连续持仓版</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-year">
    <caption id="t2">连续持仓把空窗期也利用起来，但也放大了单年波动</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">盈亏(万元)</th><th scope="col">轮数</th></tr></thead>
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
    <li><a href="continuous_statement.xlsx">continuous_statement.xlsx</a>：成交明细 86 笔 + 逐轮汇总 + 说明</li>
    <li><a href="continuous_statement.csv">continuous_statement.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/continuous_entry.py ·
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
  const B=DATA.base, C=DATA.cont;
  document.getElementById("sub").textContent =
    "plan_pb60 的两个版本：一个平仓后等到下一个到期日，一个平仓当日就开下个月；闸门（PB 分位<60% 且权利金≥30%）完全相同";

  document.getElementById("banner").innerHTML =
    "<b>结论：连续持仓收益高得多，但回撤也大得多。</b>期末 "+fmt(C.final)+" 元 vs "+fmt(B.final)+
    " 元（+70%），年化 "+pct(C.cagr)+" vs "+pct(B.cagr)+"；代价是最大回撤 "+pct(C.ddp)+" vs "+pct(B.ddp)+
    "，年化/回撤从 "+B.cagr_ratio.toFixed(2)+" 降到 "+C.cagr_ratio.toFixed(2)+"。";

  const tb=document.querySelector("#table-main tbody");
  [["等到期日（现有）", B, "#64748b"], ["平仓即开仓（连续）", C, "#b45309"]].forEach(function(r){
    const v=r[1];
    const tr=document.createElement("tr");
    tr.innerHTML='<th scope="row">'+r[0]+'</th><td>'+v.rounds+'</td><td>'+v.days+'</td>'+
      '<td>'+v.avg_hold.toFixed(0)+' 天</td><td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td>'+
      '<td>'+pct(v.ddp)+'</td><td>'+v.cagr_ratio.toFixed(2)+'</td><td>'+v.max_lots+'</td></tr>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b45309", points:DATA.eq_cont},
  ]);
  document.getElementById("cap").textContent =
    "橙线在 2019 年后拉开差距，2025-2026 年差距最大——那两年连续持仓几乎一直在场。";

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(y){
    yb.innerHTML+='<tr><th scope="row">'+y.year+'</th>'+
      '<td class="'+(y.pnl>=0?"pos":"neg")+'">'+fmt(y.pnl/10000)+'</td><td>'+y.n+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>收益 +70%：</b>期末 '+fmt(B.final)+' → '+fmt(C.final)+' 元，年化 '+pct(B.cagr)+' → '+pct(C.cagr)+
    '；轮数 70 → 86，持仓天数 1,502 → 2,401 天（+60%）。多出来的时间就是在吃 theta。</li>'+
    '<li><b>回撤 +16pp：</b>42.9% → '+pct(C.ddp)+'。因为一直在场，2024、2026 的下跌一次都没躲过。'+
    '年化/回撤 0.81 → '+C.cagr_ratio.toFixed(2)+'，风险效率略降，但绝对收益高很多。</li>'+
    '<li><b>为什么之前测的"逐日探测"是亏的、这次是赚的？</b>之前那版用的是"日频估算 PB 分位"（月末 PB × 价格比），'+
    '会把分位算偏；这次两个版本都用同一套月频分位，只改开仓时点，对比才干净。</li>'+
    '<li><b>代价：手数上限涨到 '+C.max_lots+' 组（每条腿 '+C.max_lots+' 张）。</b>2026 年的 ATM 合约日成交几万张，'+
    '占比约 5%~10%，要分批下单。</li>'+
    '<li><b>如果回撤上限是 80%</b>，连续持仓版可以接受；如果还是 50%，它已经越线了。'+
    '折中方案：连续持仓，但在回撤超过某个阈值时暂停一轮（比如权益回撤 &gt; 35% 时强制空仓）。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "continuous.json"), encoding="utf-8"))
    eq = json.load(open(os.path.join(OUT, "continuous_eq.json"), encoding="utf-8"))
    import datetime as dt
    import statistics as st

    def pack(s, trades):
        days = sum((dt.date.fromisoformat(t["平仓日"]) - dt.date.fromisoformat(t["开仓日"])).days for t in trades)
        avg = st.mean((dt.date.fromisoformat(t["平仓日"]) - dt.date.fromisoformat(t["开仓日"])).days for t in trades)
        return {"final": s["final"], "cagr": s["cagr"], "ddp": s["ddp"], "rounds": len(trades),
                "days": days, "avg_hold": avg, "cagr_ratio": s["cagr"] / s["ddp"],
                "max_lots": max(t["组数"] for t in trades)}
    base = pack(d["base"], d["base"]["trades"])
    cont = pack(d["continuous"], d["continuous"]["trades"])
    by = {}
    for t in d["continuous"]["trades"]:
        y = t["开仓日"][:4]
        by.setdefault(y, [0, 0])
        by[y][0] += t["盈亏"]
        by[y][1] += 1
    yearly = [{"year": y, "pnl": v[0], "n": v[1]} for y, v in sorted(by.items())]
    payload = {"base": base, "cont": cont, "yearly": yearly,
               "eq_base": eq["base"][::2] + [eq["base"][-1]],
               "eq_cont": eq["continuous"][::2] + [eq["continuous"][-1]]}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "continuous_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
