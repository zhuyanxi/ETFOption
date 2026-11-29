# -*- coding: utf-8 -*-
"""Render the monthly (4th Wednesday -> next 4th Wednesday) move statistics."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>510050 每月第四个星期三 → 下月第四个星期三 涨跌统计</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--accent:#8a6d3b;--band:#1f6f8b;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--accent:#d4b483;--band:#6fc3d9;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums;letter-spacing:.2px}
  .kpi-value.sm{font-size:16px;letter-spacing:-.2px}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:560px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  .table-wrapper.no-cap{max-block-size:none}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12.5px;white-space:nowrap;padding:10px 12px;border-bottom:1px solid var(--line)}
  thead th:first-child,thead th:nth-child(2),thead th:nth-child(4){text-align:left}
  tbody td,tbody th{padding:8px 12px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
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
  <h1>510050 上证50ETF · 每月第四个星期三 → 下月第四个星期三的涨跌</h1>
  <p class="sub" id="sub"></p>
</header>

<h2>核心统计<span class="hint">金额单位：元/份；涨跌额 = 下月收盘 − 本月收盘</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>每月涨跌额<span class="hint">虚线为 ±0.1 元（认沽价差的行权价宽度）</span></h2>
<figure>
  <svg id="chart-bars" role="img" aria-label="每月第四个星期三到下一个第四个星期三的收盘价涨跌额柱状图" viewBox="0 0 960 340"></svg>
  <figcaption id="cap-bars"></figcaption>
</figure>

<h2>绝对涨跌幅分布<span class="hint">期权时代 2015-02 起</span></h2>
<figure>
  <svg id="chart-hist" role="img" aria-label="每月绝对涨跌幅的分布直方图" viewBox="0 0 960 300"></svg>
  <figcaption id="cap-hist"></figcaption>
</figure>

<h2>分组统计</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="stat-h" tabindex="0">
  <table id="table-stats">
    <caption id="stat-h">全区间 vs 期权上市后</caption>
    <thead><tr><th scope="col">指标</th><th scope="col">全区间 2005-02 ~ 2026-11</th>
      <th scope="col">期权时代 2015-02 ~ 2026-11</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>逐月明细</h2>
<div class="table-wrapper" role="region" aria-labelledby="detail-h" tabindex="0">
  <table id="table-detail">
    <caption id="detail-h">共 <span id="n-cycles"></span> 个周期</caption>
    <thead><tr><th scope="col">月份</th><th scope="col">起始日</th><th scope="col">起始收盘</th>
      <th scope="col">结束日</th><th scope="col">结束收盘</th><th scope="col">涨跌额</th>
      <th scope="col">涨跌幅</th><th scope="col">|涨跌额|</th><th scope="col">|涨跌幅|</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>这对卖认沽价差意味着什么</h2>
<div class="note">
  <ol>
    <li><b>0.1 元的价差宽度，大约等于一个月 2.5%~5.3% 的跌幅。</b>期权上市以来 141 个周期里，有 <b>30 个（21.3%）</b>跌幅超过 0.1 元——这些月份卖出的 ATM 认沽会一路实值，价差基本打满最大亏损。</li>
    <li><b>月度波动不小。</b>绝对涨跌幅中位数 3.1%，p90 达到 8.6%，最大 28.9%（2015-07，股灾月）。卖 ATM 价差本质是在收这点时间价值、承担这个尾部。</li>
    <li><b>方向没有明显优势。</b>2015 年以来 78 涨 63 跌（55.3% 上涨），接近抛硬币；策略的胜率来自“没跌超过 0.1 元”的占多数，而不是方向判断。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite（etf_daily 收盘价）· 第四个星期三遇非交易日顺延至下一交易日 ·
  明细见 <code>output/monthly_wednesday_move.csv</code> · 本页为单文件离线页面，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=0)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=2)=> v==null?"–":(v*100).toFixed(d)+"%";

function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function niceTicks(min,max,count=5){
  if(min===max){min-=1;max+=1;}
  const span=max-min,step0=span/count,mag=Math.pow(10,Math.floor(Math.log10(step0)));
  const norm=step0/mag;
  const step=(norm<=1?1:norm<=2?2:norm<=2.5?2.5:norm<=5?5:10)*mag;
  const lo=Math.floor(min/step)*step,hi=Math.ceil(max/step)*step,ticks=[];
  for(let v=lo;v<=hi+step*0.5;v+=step)ticks.push(+v.toFixed(10));
  return {lo,hi,ticks};
}

function barChart(svg, rows){
  const W=960,H=340,m={l:64,r:20,t:18,b:34};
  svg.innerHTML="";
  const vals=rows.map(r=>r.change);
  const t1=niceTicks(Math.min(0,...vals),Math.max(0,...vals),6);
  const lo=t1.lo,hi=t1.hi,ticks=t1.ticks;
  const y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  const band=(W-m.l-m.r)/rows.length;
  const zero=y(0);
  ticks.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.4:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t,2);
  });
  [[0.1,"+0.1"],[-0.1,"−0.1"]].forEach(function(pair){
    const v=pair[0], lab=pair[1];
    el("line",{x1:m.l,x2:W-m.r,y1:y(v),y2:y(v),stroke:"var(--band)",
      "stroke-opacity":0.75,"stroke-width":1.2,"stroke-dasharray":"5 4"},svg);
    const tx=el("text",{x:W-m.r-4,y:y(v)-5,"text-anchor":"end","font-size":10.5,
      fill:"var(--band)","fill-opacity":0.9},svg);
    tx.textContent=lab;
  });
  rows.forEach(function(r,i){
    const cx=m.l+band*(i+0.5);
    const yy=y(r.change);
    const rect=el("rect",{x:cx-Math.max(1,band*0.34),y:Math.min(yy,zero),
      width:Math.max(1,band*0.68),height:Math.max(1,Math.abs(yy-zero)),
      fill:r.change>=0?"var(--up)":"var(--down)","fill-opacity":0.85,rx:0.8},svg);
    const tt=el("title",{},rect);
    tt.textContent=r.month+"："+fmt(r.change,3)+" 元（"+pct(r.pct)+"）";
  });
  const stepLbl=Math.max(1,Math.round(rows.length/8));
  rows.forEach(function(r,i){
    const last=i===rows.length-1;
    if(!last && (i%stepLbl!==0 || rows.length-1-i<stepLbl*0.6))return;
    const cx=m.l+band*(i+0.5);
    const tx=el("text",{x:last?W-m.r:cx,y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=r.month;
  });
}

function histChart(svg, values, binWidth){
  const W=960,H=300,m={l:64,r:20,t:18,b:36};
  svg.innerHTML="";
  const maxV=Math.max.apply(null,values);
  const nBins=Math.ceil(maxV/binWidth);
  const counts=new Array(nBins).fill(0);
  values.forEach(function(v){let b=Math.floor(v/binWidth);if(b>=nBins)b=nBins-1;if(b<0)b=0;counts[b]++;});
  const t1=niceTicks(0,Math.max.apply(null,counts),5);
  const lo=t1.lo,hi=t1.hi,ticks=t1.ticks;
  const y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  const band=(W-m.l-m.r)/nBins;
  ticks.forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t;
  });
  counts.forEach(function(c,i){
    const h=(H-m.t-m.b)*c/Math.max.apply(null,counts);
    const rect=el("rect",{x:m.l+band*i+1.5,y:H-m.b-h,width:Math.max(1,band-3),height:h,
      fill:"var(--accent)","fill-opacity":0.85,rx:2},svg);
    const tt=el("title",{},rect);
    tt.textContent=(i*binWidth*100).toFixed(1)+"%~"+((i+1)*binWidth*100).toFixed(1)+"%："+c+" 个月";
  });
  const stepLbl=Math.ceil(nBins/8);
  for(let i=0;i<=nBins;i+=stepLbl){
    const tx=el("text",{x:m.l+band*i,y:H-m.b+16,"text-anchor":"middle","font-size":10.5,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=(i*binWidth*100).toFixed(0)+"%";
  }

}

function kpi(label,value,note,cls){
  const li=document.createElement("li");
  li.innerHTML='<div class="kpi-label">'+label+'</div>'+
    '<div class="kpi-value '+(cls||"")+'">'+value+'</div>'+
    '<div class="kpi-note">'+(note||"")+'</div>';
  return li;
}

function render(){
  const S=DATA.stats, opt=S.options_era, all=S.all, C=DATA.cycles;
  document.getElementById("sub").textContent =
    "区间 "+C[0].start_date+" ~ "+C[C.length-1].end_date+" · 共 "+C.length+" 个周期 · "+
    "第四个星期三遇非交易日顺延 · 涨跌额 = 下月收盘 − 本月收盘";

  const k=document.getElementById("kpis");
  [
    ["平均绝对涨跌额", fmt(opt.abs_mean,3)+" 元", "中位 "+fmt(opt.abs_median,3)+" 元 · 标准差 "+fmt(opt.abs_std,3)],
    ["平均绝对涨跌幅", pct(opt.pct_mean), "中位 "+pct(opt.pct_median)+" · p90 "+pct(opt.pct_p90)],
    ["上涨 / 下跌", opt.up+" / "+opt.down, "上涨占比 "+pct(opt.up_ratio,1)+"（全区间 "+pct(all.up_ratio,1)+"）"],
    ["最大单月涨跌", "+"+fmt(opt.max_up,3)+" / "+fmt(opt.max_down,3,), "元/份 · 2015-03 / 2015-07", "sm"],
    ["|涨跌| > 0.1 元", pct(opt.over_0_1/opt.n,1), opt.over_0_1+"/"+opt.n+" 个月 · 其中下跌超 0.1 元 "+opt.down_over_0_1+" 个"],
    ["价差宽度换算", "≈ 2.5%~5.3%", "0.1 元 ÷ ETF 价格（2015 以来 1.89~4.01 元）"],
  ].forEach(function(x){k.appendChild(kpi(x[0],x[1],x[2],x[3]));});

  barChart(document.getElementById("chart-bars"), C);
  document.getElementById("cap-bars").textContent =
    "红=上涨、绿=下跌；"+C[0].month+" 至 "+C[C.length-1].month+"，共 "+C.length+" 个周期。"+
    "跌破 −0.1 元虚线的月份，卖出的 ATM 认沽价差会打满最大亏损（期权上市后共 "+opt.down_over_0_1+" 个）。";

  histChart(document.getElementById("chart-hist"),
    C.filter(function(c){return c.start_date>="2015-02-09";}).map(function(c){return c.abs_pct;}), 0.005);
  document.getElementById("cap-hist").textContent =
    "期权上市以来 "+opt.n+" 个月的绝对涨跌幅分布；均值 "+pct(opt.pct_mean)+"，中位 "+pct(opt.pct_median)+
    "，最极端 "+pct(opt.pct_max)+"（2015-07）。";

  const sb=document.querySelector("#table-stats tbody");
  const rows=[
    ["周期数", all.n, opt.n],
    ["上涨 / 下跌 / 平", all.up+" / "+all.down+" / "+all.flat, opt.up+" / "+opt.down+" / "+opt.flat],
    ["上涨占比", pct(all.up_ratio,1), pct(opt.up_ratio,1)],
    ["平均绝对涨跌额(元)", fmt(all.abs_mean,4), fmt(opt.abs_mean,4)],
    ["中位绝对涨跌额(元)", fmt(all.abs_median,4), fmt(opt.abs_median,4)],
    ["绝对涨跌额标准差(元)", fmt(all.abs_std,4), fmt(opt.abs_std,4)],
    ["绝对涨跌额 p25 / p75 / p90(元)",
      fmt(all.abs_p25,3)+" / "+fmt(all.abs_p75,3)+" / "+fmt(all.abs_p90,3),
      fmt(opt.abs_p25,3)+" / "+fmt(opt.abs_p75,3)+" / "+fmt(opt.abs_p90,3)],
    ["最大绝对涨跌额(元)", fmt(all.abs_max,3), fmt(opt.abs_max,3)],
    ["平均绝对涨跌幅", pct(all.pct_mean), pct(opt.pct_mean)],
    ["中位绝对涨跌幅", pct(all.pct_median), pct(opt.pct_median)],
    ["绝对涨跌幅标准差", pct(all.pct_std), pct(opt.pct_std)],
    ["绝对涨跌幅 p90 / 最大", pct(all.pct_p90)+" / "+pct(all.pct_max), pct(opt.pct_p90)+" / "+pct(opt.pct_max)],
    ["|涨跌额| > 0.1 元的月份", all.over_0_1+"（"+pct(all.over_0_1/all.n,1)+"）", opt.over_0_1+"（"+pct(opt.over_0_1/opt.n,1)+"）"],
    ["其中下跌 > 0.1 元", all.down_over_0_1+"（"+pct(all.down_over_0_1/all.n,1)+"）", opt.down_over_0_1+"（"+pct(opt.down_over_0_1/opt.n,1)+"）"]
  ];
  rows.forEach(function(r){
    const tr=document.createElement("tr");
    tr.innerHTML='<th scope="row">'+r[0]+'</th><td>'+r[1]+'</td><td>'+r[2]+'</td>';
    sb.appendChild(tr);
  });

  const tb=document.querySelector("#table-detail tbody");
  tb.innerHTML=C.map(function(c){
    const cls=c.change>=0?"pos":"neg";
    return '<tr><th scope="row">'+c.month+'</th>'+
      '<td>'+c.start_date+'</td><td>'+fmt(c.start_close,3)+'</td>'+
      '<td>'+c.end_date+'</td><td>'+fmt(c.end_close,3)+'</td>'+
      '<td class="'+cls+'">'+fmt(c.change,3)+'</td>'+
      '<td class="'+cls+'">'+pct(c.pct)+'</td>'+
      '<td>'+fmt(c.abs_change,3)+'</td><td>'+pct(c.abs_pct)+'</td></tr>';
  }).join("");
  document.getElementById("n-cycles").textContent=C.length;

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
    data = json.load(open(os.path.join(OUT, "monthly_wednesday_move.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(data, ensure_ascii=False))
    out = os.path.join(OUT, "monthly_wednesday_move.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
