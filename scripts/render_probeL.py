# -*- coding: utf-8 -*-
"""Render 低权利金探测 报告."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>低权利金探测（PB&lt;70% 且权利金≤30%）</title>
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
  .table-wrapper{overflow:auto;max-inline-size:100%;max-height:520px;container-type:inline-size;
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
  <h1>低权利金探测 · PB&lt;70% 且权利金 ≤ 30%</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、结果对比<span class="hint">30 万本金，50% 保证金，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">正常开仓不变（PB 分位 &lt; 60% 且权利金 ≥ 30%）；"探测条件"= 正常条件不满足时的补充入场</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">其中探测</th>
      <th scope="col">探测盈亏</th><th scope="col">探测胜率</th><th scope="col">期末资金</th>
      <th scope="col">年化</th><th scope="col">最大回撤%</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>基准（不探测）</span>
                      <span><i style="background:#b91c1c"></i>探测 权利金≤30%</span>
                      <span><i style="background:#2e7d32"></i>探测 权利金≤25%（最好的低权利金档）</span></div>
  <svg id="chart" role="img" aria-label="资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、高权利金 vs 低权利金<span class="hint">两种探测的胜负结构完全相反</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-cmp">
    <caption id="t2">同样是"正常条件不满足时的补充入场"，一个选高权利金、一个选低权利金</caption>
    <thead><tr><th scope="col">探测条件</th><th scope="col">探测笔数</th><th scope="col">胜率</th>
      <th scope="col">均盈</th><th scope="col">均亏</th><th scope="col">盈亏比</th>
      <th scope="col">探测累计盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、49 笔低权利金探测里最差的 8 笔</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-worst">
    <caption id="t3">薄权利金 + 大亏 = 单笔就能吃掉几十笔的利润</caption>
    <thead><tr><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">权利金/宽度</th>
      <th scope="col">组数</th><th scope="col">盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<h2>六、交割单</h2>
<div class="note">
  <ul>
    <li><a href="probeL_statement.xlsx">probeL_statement.xlsx</a>：成交明细 118 笔 + 逐轮汇总 + 说明</li>
    <li><a href="probeL_statement.csv">probeL_statement.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/probe_low_credit.py ·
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
    el("path",{d:dpath,fill:"none",stroke:s.color,"stroke-width":1.6,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  const M=DATA.matrix, B=DATA.base;
  document.getElementById("sub").textContent =
    "正常条件不满足时，改为逐日探测：PB 分位 < 70% 且权利金/宽度 ≤ 30% 就开仓，仍到期前第 6 个交易日平仓";

  document.getElementById("banner").innerHTML =
    "<b>结论：胜率很高，但不赚钱。</b>低权利金探测 49 笔胜率 <b>69%</b>，可探测部分还是亏了 76 万——"+
    "因为均盈 "+fmt(DATA.stats["70_30"].avg_win)+" 元、均亏 "+fmt(DATA.stats["70_30"].avg_loss)+" 元，盈亏比只有 "+
    DATA.stats["70_30"].payoff.toFixed(2)+"。期末 "+fmt(M["70_30"].final)+" 元，仍低于不探测的 "+fmt(B.final)+" 元。";

  const tb=document.querySelector("#table-main tbody");
  const rows=[
    ["不探测（基准）", 70, 0, null, null, B.final, B.cagr, B.ddp],
    ["探测 PB<70% 且权利金≤30%（你的条件）", M["70_30"].rounds, M["70_30"].probe_n, M["70_30"].probe_pnl, M["70_30"].probe_win, M["70_30"].final, M["70_30"].cagr, M["70_30"].ddp],
    ["探测 PB<70% 且权利金≤25%", M["70_25"].rounds, M["70_25"].probe_n, M["70_25"].probe_pnl, M["70_25"].probe_win, M["70_25"].final, M["70_25"].cagr, M["70_25"].ddp],
    ["探测 PB<60% 且权利金≤30%", M["60_30"].rounds, M["60_30"].probe_n, M["60_30"].probe_pnl, M["60_30"].probe_win, M["60_30"].final, M["60_30"].cagr, M["60_30"].ddp],
    ["探测 PB<70% 且权利金≤35%", M["70_35"].rounds, M["70_35"].probe_n, M["70_35"].probe_pnl, M["70_35"].probe_win, M["70_35"].final, M["70_35"].cagr, M["70_35"].ddp],
    ["对照：探测权利金≥40%（上一版）", DATA.high.rounds, DATA.high.probe_n, DATA.high.probe_pnl, DATA.high.probe_win, DATA.high.final, DATA.high.cagr, DATA.high.ddp],
  ];
  rows.forEach(function(r,i){
    const tr=document.createElement("tr");
    if(i===1) tr.className="key";
    tr.innerHTML='<th scope="row">'+r[0]+'</th><td>'+r[1]+'</td><td>'+r[2]+'</td>'+
      '<td class="'+(r[3]==null?"":(r[3]<0?"neg":"pos"))+'">'+(r[3]==null?"–":fmt(r[3]))+'</td>'+
      '<td>'+(r[4]==null?"–":pct(r[4]))+'</td>'+
      '<td>'+fmt(r[5])+'</td><td>'+pct(r[6])+'</td><td>'+pct(r[7])+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b91c1c", points:DATA.eq_30},
    {color:"#2e7d32", points:DATA.eq_25},
  ]);
  document.getElementById("cap").textContent =
    "三条线在 2023 年后明显分叉：低权利金探测多做的那 49 轮，在 2023-11、2026-02 各有一次百万级亏损。";

  const cb=document.querySelector("#table-cmp tbody");
  [["低权利金 ≤30%（本页）", DATA.stats["70_30"], M["70_30"]],
   ["低权利金 ≤25%", DATA.stats["70_25"], M["70_25"]],
   ["高权利金 ≥40%（上一版）", DATA.stats["high"], DATA.high]].forEach(function(r){
    const s=r[1], m=r[2];
    cb.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td>'+m.probe_n+'</td><td>'+pct(m.probe_win)+'</td>'+
      '<td>'+fmt(s.avg_win)+'</td><td>'+fmt(s.avg_loss)+'</td><td>'+s.payoff.toFixed(2)+'</td>'+
      '<td class="'+(m.probe_pnl>=0?"pos":"neg")+'">'+fmt(m.probe_pnl)+'</td></tr>';
  });

  const wb=document.querySelector("#table-worst tbody");
  DATA.worst.forEach(function(t){
    wb.innerHTML+='<tr><th scope="row">'+t["开仓日"]+'</th><td>'+t["平仓日"]+'</td>'+
      '<td>'+pct(t["权利金/宽度"])+'</td><td>'+t["组数"]+'</td>'+
      '<td class="neg">'+fmt(t["盈亏(元)"])+'</td></tr>';
  });

  const s30=DATA.stats["70_30"], s25=DATA.stats["70_25"];
  document.getElementById("notes").innerHTML =
    '<li><b>胜率 69% 却亏钱，问题在盈亏比。</b>均盈 '+fmt(s30.avg_win)+' 元、均亏 '+fmt(s30.avg_loss)+
    ' 元，盈亏比 '+s30.payoff.toFixed(2)+'；按 69% 胜率算，期望 = 0.69×'+fmt(s30.avg_win)+' − 0.31×'+fmt(Math.abs(s30.avg_loss))+
    ' ≈ '+fmt(0.69*s30.avg_win - 0.31*Math.abs(s30.avg_loss))+' 元/笔，是负的。</li>'+
    '<li><b>薄权利金是"捡钢镚"。</b>每次收 200 多元/组，但一旦被打穿就是 500~1000 元/组的满仓亏损。49 笔里有 3 笔单笔亏超 80 万（2023-11-24、2026-02-27、2023-02-23），直接吃掉其余 46 笔的利润。</li>'+
    '<li><b>和"高权利金探测"正好互补成两种失败方式：</b>高权利金（≥40%）胜率只有 33%，靠大赚小亏也救不回来；低权利金（≤30%）胜率 69%，但盈亏比 0.39，同样不赚钱。<b>两头都不行。</b></li>'+
    '<li><b>把阈值收到 ≤25% 只是勉强打平</b>（探测 +9.8 万），但期末 645 万仍低于不探测的 978 万——因为多做的 46 轮增加了波动和回撤（57.6% vs 42.9%），拖累了复利。</li>'+
    '<li><b>结论：</b>"正常条件不满足"的那些月份，无论权利金贵还是便宜，都不是好的卖权时点。闸门让你空仓，是有道理的。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    base = json.load(open(os.path.join(OUT, "plan_pb60.json"), encoding="utf-8"))
    matrix = json.load(open(os.path.join(OUT, "probeL_matrix.json"), encoding="utf-8"))
    d30 = json.load(open(os.path.join(OUT, "probeL_70_30.json"), encoding="utf-8"))
    d25 = json.load(open(os.path.join(OUT, "probeL_70_25.json"), encoding="utf-8"))
    high = json.load(open(os.path.join(OUT, "probe_70_40.json"), encoding="utf-8"))
    high_m = json.load(open(os.path.join(OUT, "probe_matrix.json"), encoding="utf-8"))["70_40"]

    def stats_of(d):
        p = [t for t in d["trades"] if t["模式"] == "探测"]
        wins = [t["盈亏(元)"] for t in p if t["盈亏(元)"] > 0]
        loss = [t["盈亏(元)"] for t in p if t["盈亏(元)"] <= 0]
        return {"avg_win": sum(wins) / len(wins) if wins else 0,
                "avg_loss": sum(loss) / len(loss) if loss else 0,
                "payoff": (sum(wins) / len(wins)) / abs(sum(loss) / len(loss)) if wins and loss else 0}
    worst = sorted([t for t in d30["trades"] if t["模式"] == "探测"], key=lambda t: t["盈亏(元)"])[:8]
    payload = {
        "base": {"final": 9778835, "cagr": 0.346, "ddp": 0.429},
        "matrix": matrix,
        "high": {"rounds": high["rounds"], "probe_n": high["probe_n"], "probe_pnl": high["probe_pnl"],
                 "probe_win": high["probe_win"], "final": high["final"], "cagr": high["cagr"],
                 "ddp": high["ddp"]},
        "stats": {"70_30": stats_of(d30), "70_25": stats_of(d25), "high": stats_of(high)},
        "worst": worst,
        "eq_base": base["equity"], "eq_30": d30["equity"], "eq_25": d25["equity"],
    }
    for k in ("eq_base", "eq_30", "eq_25"):
        pts = payload[k]
        payload[k] = pts[::2] + [pts[-1]]
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "probeL_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
