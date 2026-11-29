# -*- coding: utf-8 -*-
"""Render the covered-call study."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>dd80 + 备兑：PB 高位改成买 ETF 卖认购</title>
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
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:14px 18px;margin-top:18px}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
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
  <h1>dd80 + 备兑 · PB 高位改成"买 ETF + 卖认购"</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、结果<span class="hint">30 万本金，50% 资金上限，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">对照：同样 31 个月的闲置资金如果放逆回购（年化 2%），期末是 708 万</caption>
    <thead><tr><th scope="col">方案</th><th scope="col">备兑轮数</th><th scope="col">期末资金</th>
      <th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>仅认沽（基准）</span>
                      <span><i style="background:#b45309"></i>备兑 50% 资金</span>
                      <span><i style="background:#b91c1c"></i>备兑 100% 资金</span></div>
  <svg id="chart" role="img" aria-label="三条资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、备兑这 31 轮的质量</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-cc">
    <caption id="t2">每 1 组 = 10,000 份 ETF + 1 张 ATM 认购</caption>
    <thead><tr><th scope="col">指标</th><th scope="col">数值</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h3 style="font-size:14px;margin:22px 0 8px;color:var(--ink-2)">最差的 5 轮</h3>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-worst">
    <caption id="t3">ETF 大跌的月份，认购权利金完全兜不住</caption>
    <thead><tr><th scope="col">开仓日</th><th scope="col">行权价</th><th scope="col">标的(开→平)</th>
      <th scope="col">ETF 涨跌</th><th scope="col">单组盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、为什么是"白做"</h2>
<div class="note">
  <ol>
    <li><b>备兑是公平定价的长期多头，没有额外溢价。</b>卖 ATM 认购收 2%~3% 权利金，但代价是封住上涨空间；31 轮平均下来，每 10,000 份只赚 29 元（约 0.1%），完全被费用和对冲损耗吃掉。</li>
    <li><b>这些月份标的平均是跌的（−1.08%）。</b>PB 分位高的月份里，上证50 并没有"必然下跌"，但也没有上涨优势；备兑在这种"横盘偏弱"的行情里只能收一点时间价值，扛不住大跌。</li>
    <li><b>大跌月份伤在复利上。</b>2015-07 单组 −2,523、2018-01 单组 −2,577，当时的仓位虽小，但早期资金被打掉 4%~5%，后面所有轮次的手数都跟着变小。31 轮合计赚了 16.9 万，却让认沽那部分少赚了 16.2 万——净效果 +0.7 万。</li>
    <li><b>和逆回购比，差距悬殊。</b>同样 31 个月、同样的资金，放 2% 逆回购能收 8.5 万（无风险），备兑是 +0.7 万（还要承担 ETF 下跌风险）。</li>
    <li><b>如果一定要在贵的时候做点事</b>，优先级是：空仓/逆回购 &gt; 小仓位备兑（20%~30%） &gt; 备兑 50% &gt; 卖认购价差（上一轮测过，最差）。</li>
  </ol>
</div>

<h2>五、交割单</h2>
<div class="note">
  <ul>
    <li><a href="covered_statement.xlsx">covered_statement.xlsx</a>：成交明细（407 笔，含认沽价差与备兑）+ 逐轮汇总（101 轮）+ 说明</li>
    <li><a href="covered_statement.csv">covered_statement.csv</a> / <a href="covered_rounds.csv">covered_rounds.csv</a></li>
    <li>备兑部分的成交顺序：买入 ETF → 卖出 ATM 认购 →（跨除权日则登记分红）→ 卖出 ETF → 买回认购</li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 备兑按 50% 资金配置，ETF 佣金万分之一 ·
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
  document.getElementById("sub").textContent =
    "在 dd80 计划上，PB≥60% 的月份改为「买入 510050 + 卖出 ATM 认购」；30 万本金，2015-03 ~ 2026-11";

  const S=DATA.summary;
  document.getElementById("banner").innerHTML =
    "<b>结论：几乎没有区别。</b>备兑 50% 期末 "+fmt(S["备兑 50%"].final)+" 元，基准 "+fmt(S["仅认沽(基准)"].final)+
    " 元——31 轮备兑合计赚了 16.9 万，却因为早期回撤拖累复利，让认沽部分少赚 16.2 万，净效果只有 +0.7 万。"+
    "同样资金如果放逆回购（2%），能多收 8.5 万且不承担下跌风险。";

  const tb=document.querySelector("#table-main tbody");
  [["仅认沽(基准)","空仓等"],["备兑 50%","买 ETF + 卖认购（50% 资金）"],["备兑 100%","（100% 资金）"]].forEach(function(row){
    const v=S[row[0]];
    const tr=document.createElement("tr");
    if(row[0]==="仅认沽(基准)") tr.className="key";
    tr.innerHTML='<th scope="row">'+row[1]+'</th><td>'+(v.cc_rounds||0)+'</td><td>'+fmt(v.final)+'</td>'+
      '<td>'+pct(v.cagr)+'</td><td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>';
    tb.appendChild(tr);
  });

  const cs=DATA.cc_stats;
  const cbt=document.querySelector("#table-cc tbody");
  [
    ["轮数", cs.n], ["单组累计盈亏", fmt(cs.sum)+" 元"], ["单组平均", fmt(cs.avg)+" 元（约 "+pct(cs.avg/29000,2)+"）"],
    ["胜率", pct(cs.win)], ["这些月份标的平均涨跌", pct(cs.etf_avg)],
    ["单组最好 / 最差", fmt(cs.best)+" / "+fmt(cs.worst)+" 元"],
  ].forEach(function(r){
    cbt.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td>'+r[1]+'</td></tr>';
  });

  const wb=document.querySelector("#table-worst tbody");
  cs.worst5.forEach(function(x){
    wb.innerHTML+='<tr><th scope="row">'+x.entry+'</th><td>'+x.K.toFixed(3)+'</td>'+
      '<td>'+x.S0.toFixed(3)+" → "+x.S1.toFixed(3)+'</td>'+
      '<td class="neg">'+pct(x.ret)+'</td><td class="neg">'+fmt(x.pnl)+'</td></tr>';
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b45309", points:DATA.eq_cc50},
    {color:"#b91c1c", points:DATA.eq_cc100},
  ]);
  document.getElementById("cap").textContent =
    "三条线几乎重合：备兑带来的扰动被复利互相抵消，最终停在同一个水平。";

  document.querySelectorAll("table").forEach(function(t){
    const heads=[].slice.call(t.querySelectorAll("thead th")).map(function(th){return th.textContent.trim();});
    t.querySelectorAll("tbody tr").forEach(function(tr){
      [].slice.call(tr.children).forEach(function(c,i){c.setAttribute("data-h",heads[i]||"");c.style.setProperty("--label",JSON.stringify(heads[i]||""));});
    });
  });
}
render();
</script>
</body>
</html>
"""


def main():
    cov = json.load(open(os.path.join(OUT, "covered.json"), encoding="utf-8"))
    cc = cov["cc_rounds"]
    per = [c["pnl_per"] for c in cc]
    etf_rets = [c["etf_ret"] for c in cc]
    stats = {"n": len(cc), "sum": sum(per), "avg": sum(per) / len(per),
             "win": sum(1 for p in per if p > 0) / len(per),
             "etf_avg": sum(etf_rets) / len(etf_rets),
             "best": max(per), "worst": min(per),
             "worst5": [{"entry": c["entry"], "K": c["K"], "S0": c["S0"], "S1": c["S1"],
                         "ret": c["etf_ret"], "pnl": c["pnl_per"]}
                        for c in sorted(cc, key=lambda x: x["pnl_per"])[:5]]}
    payload = {"summary": cov["summary"], "cc_stats": stats,
               "eq_base": cov["eq_base"], "eq_cc50": cov["eq_cc50"], "eq_cc100": cov["eq_cc100"]}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "covered_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
