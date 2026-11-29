# -*- coding: utf-8 -*-
"""Render idle-period OHLC stats."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>空仓期 · 上证50ETF 的 OHLC 与分布</title>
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
  <h1>空仓期 · 上证50ETF 的 OHLC 与分布</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、open − low 的分布<span class="hint">空仓期内标的从起始开盘往下走了多少</span></h2>
<figure>
  <svg id="chart-ol" role="img" aria-label="空仓期 open-low 直方图" viewBox="0 0 960 300"></svg>
  <figcaption id="cap-ol"></figcaption>
</figure>

<h2>二、close − open 的分布<span class="hint">空仓期内标的整体涨跌（负值=下跌）</span></h2>
<figure>
  <svg id="chart-co" role="img" aria-label="空仓期 close-open 直方图" viewBox="0 0 960 300"></svg>
  <figcaption id="cap-co"></figcaption>
</figure>

<h2>三、持仓 vs 空仓<span class="hint">对比两段的标的走势</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-cmp">
    <caption id="t1">"持仓期"= 70 个交易周期；"短空窗"= 到期前平仓到下一到期日之间的 5 个交易日；"长空仓"= 闸门挡住的整月。* 持仓期一行 close−open 为收益率口径（close/open−1），其余为元</caption>
    <thead><tr><th scope="col">区间类型</th><th scope="col">段数</th><th scope="col">交易日</th>
      <th scope="col">open − low 均值/中位</th><th scope="col">close − open 均值/中位</th><th scope="col">上涨占比</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、最长的 8 个空仓期<span class="hint">闸门关闭最久的时候发生了什么</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-long">
    <caption id="t2">按空仓交易日数排序</caption>
    <thead><tr><th scope="col">#</th><th scope="col">空仓起</th><th scope="col">空仓止</th><th scope="col">交易日</th>
      <th scope="col">open</th><th scope="col">high</th><th scope="col">low</th><th scope="col">close</th>
      <th scope="col">open−low</th><th scope="col">close−open</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<footer>
  数据源：output/plan_pb60_period_ohlc.csv 的周期划分 + etf_daily · 全部 69 段明细见 output/idle_period_ohlc.csv ·
  本页为单文件离线报告，无外部依赖。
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
function hist(svg, hist, opts){
  const W=960,H=300,m={l:56,r:20,t:20,b:52};
  svg.innerHTML="";
  const maxN=Math.max.apply(null,hist.map(h=>h.n)) || 1;
  const bw=(W-m.l-m.r)/hist.length;
  hist.forEach(function(h,i){
    const x=m.l+i*bw+5, w=bw-10;
    const hgt=(h.n/maxN)*(H-m.t-m.b);
    const y=H-m.b-hgt;
    el("rect",{x:x,y:y,width:w,height: Math.max(hgt,0.5),rx:3,
      fill: opts.pos(h) ? "var(--up)" : "var(--down)","fill-opacity":0.55},svg);
    const t=el("text",{x:x+w/2,y:y-7,"text-anchor":"middle","font-size":11.5,
      fill:"currentColor","fill-opacity":0.75},svg);
    t.textContent=h.n;
    const lab=el("text",{x:x+w/2,y:H-m.b+17,"text-anchor":"middle","font-size":10.5,
      fill:"currentColor","fill-opacity":0.6},svg);
    lab.textContent=opts.label(h);
  });
  const ax=el("text",{x:(m.l+W-m.r)/2,y:H-8,"text-anchor":"middle","font-size":11,
    fill:"currentColor","fill-opacity":0.6},svg);
  ax.textContent=opts.x;
}
function render(){
  const S=DATA.stats;
  document.getElementById("sub").textContent =
    "plan_pb60（PB<60% 闸门 + 50% 保证金）的 "+DATA.n+" 段空仓期，共 "+DATA.days+
    " 个交易日，占回测期的 "+pct(DATA.days/DATA.total_days,0)+"；标的 510050 的区间 OHLC 与分布";

  const k=document.getElementById("kpis");
  [
    ["空仓段数", DATA.n, "短空窗 "+DATA.short.n+" 段 / 长空仓 "+DATA.long.n+" 段"],
    ["空仓交易日", DATA.days, "占 "+pct(DATA.days/DATA.total_days,0)+" 的交易日"],
    ["open−low", fmt(S.ol_mean,3)+" / "+fmt(S.ol_median,3), "均值 / 中位（元）"],
    ["close−open", fmt(S.co_mean,3)+" / "+fmt(S.co_median,3), "均值 / 中位；上涨占比 "+pct(S.up_share,0)],
    ["长空仓 close−open", fmt(DATA.long.co_mean,3), "中位 "+fmt(DATA.long.co_median,3)+"，仅 "+pct(DATA.long.up_share,0)+" 上涨"],
    ["持仓期 close−open", pct(DATA.hold.mean,2), "中位口径：正收益，"+pct(DATA.hold.up_share,0)+" 上涨"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  hist(document.getElementById("chart-ol"), DATA.hist_ol, {
    pos: h => true,
    label: h => (h.lo===0?"0":h.lo.toFixed(2))+"~"+h.hi.toFixed(2),
    x: "open − low（元）/ 空仓段数",
  });
  document.getElementById("cap-ol").textContent =
    "长空仓期（>10 个交易日）的 open−low 中位数 0.158 元，远大于短空窗的 0.030——闸门关掉的往往是波动更大的月份。";

  hist(document.getElementById("chart-co"), DATA.hist_co, {
    pos: h => h.lo >= 0,
    label: h => (h.lo===-9?"<":h.lo.toFixed(2))+" ~ "+(h.hi===9?">":h.hi.toFixed(2)),
    x: "close − open（元）/ 空仓段数（红色=上涨，绿色=下跌）",
  });
  document.getElementById("cap-co").textContent =
    "整体略偏左：空仓期标的平均跌 0.030 元，只有 "+pct(S.up_share,0)+" 的段是上涨的。";

  const tb=document.querySelector("#table-cmp tbody");
  const rows=[
    ["持仓期（70 段）", DATA.hold.n, "-", "0.083 / 0.060", pct(DATA.hold.mean,2)+"*", pct(DATA.hold.up_share,0)],
    ["短空窗 ≤10 日", DATA.short.n, DATA.short.days,
      fmt(DATA.short.ol_mean,3)+" / "+fmt(DATA.short.ol_median,3),
      fmt(DATA.short.co_mean,3)+" / "+fmt(DATA.short.co_median,3), pct(DATA.short.up_share,0)],
    ["长空仓 >10 日", DATA.long.n, DATA.long.days,
      fmt(DATA.long.ol_mean,3)+" / "+fmt(DATA.long.ol_median,3),
      fmt(DATA.long.co_mean,3)+" / "+fmt(DATA.long.co_median,3), pct(DATA.long.up_share,0)],
  ];
  rows.forEach(function(r,i){
    const tr=document.createElement("tr");
    if(i===2) tr.className="key";
    tr.innerHTML='<th scope="row">'+r[0]+'</th><td>'+r[1]+'</td><td>'+r[2]+'</td>'+
      '<td>'+r[3]+'</td><td>'+r[4]+'</td><td>'+r[5]+'</td>';
    tb.appendChild(tr);
  });

  const lb=document.querySelector("#table-long tbody");
  DATA.longest.forEach(function(g){
    lb.innerHTML+='<tr><th scope="row">'+g["序号"]+'</th><td>'+g["空仓起始"]+'</td><td>'+g["空仓结束"]+'</td>'+
      '<td>'+g["交易日"]+'</td><td>'+g.open.toFixed(3)+'</td><td>'+g.high.toFixed(3)+'</td>'+
      '<td>'+g.low.toFixed(3)+'</td><td>'+g.close.toFixed(3)+'</td>'+
      '<td>'+fmt(g["open-low"],3)+'</td>'+
      '<td class="'+(g["close-open"]>=0?"pos":"neg")+'">'+fmt(g["close-open"],3)+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>空仓时间远比想象中长。</b>'+DATA.n+' 段空仓合计 '+DATA.days+' 个交易日，占回测期的 '+pct(DATA.days/DATA.total_days,0)+
    '；其中长空仓 '+DATA.long.n+' 段就占了 '+DATA.long.days+' 天（最长一段 '+DATA.longest[0]["交易日"]+' 个交易日，从 '+DATA.longest[0]["空仓起始"]+' 到 '+DATA.longest[0]["空仓结束"]+'）。</li>'+
    '<li><b>闸门确实躲开了下跌。</b>长空仓期的 close−open 平均 '+fmt(DATA.long.co_mean,3)+' 元、中位 '+fmt(DATA.long.co_median,3)+
    '，只有 '+pct(DATA.long.up_share,0)+' 的段落上涨；对比持仓期的 '+pct(DATA.hold.mean,2)+' 和 '+pct(DATA.hold.up_share,0)+' 上涨——被挡掉的那些月份整体是偏弱的。</li>'+
    '<li><b>代价是错过反弹。</b>长空仓的 open−low 中位数 0.158 元，说明这些月份波动更大；闸门关着的时候，既躲过了下跌，也错过了随后的回升——这是估值择时的固有成本。</li>'+
    '<li><b>短空窗只有 5 个交易日。</b>到期前 6 个交易日平仓、到到期日再开仓，中间这 5 天的标的平均微涨 '+fmt(DATA.short.co_mean,3)+
    ' 元、上涨占比 '+pct(DATA.short.up_share,0)+'，接近随机——这个"空窗"对策略几乎没有影响，但省下了一次交易成本。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "idle_period.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "idle_period.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
