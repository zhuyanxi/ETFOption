# -*- coding: utf-8 -*-
"""Render hybrid strategy report."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>混合策略：PB&lt;1.1 深价值加仓 + 分位闸门</title>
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
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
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
  <h1>混合策略 · PB&lt;1.1 深价值加仓 + 分位闸门</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<ul class="kpis" id="kpis"></ul>

<h2>一、三个版本<span class="hint">30 万本金，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">"加仓 3/6/9%" 与"无加仓"完全相同——因为深价值月份的收盘回撤从未超过 1.5%</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">成交笔数</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>无加仓（= 现有 plan_pb60）</span>
                      <span><i style="background:#b45309"></i>加仓 0.5%/1%/1.5%（实际生效）</span></div>
  <svg id="chart" role="img" aria-label="混合策略资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、深价值档的 7 轮 + 6 笔加仓</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-deep">
    <caption id="t2">首仓 50%，跌破 0.5%/1%/1.5% 分别加到 60%/70%/80%</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">类型</th>
      <th scope="col">行权价</th><th scope="col">组数</th><th scope="col">盈亏</th></tr></thead>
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
    <li><a href="hybrid_statement.xlsx">hybrid_statement.xlsx</a>：成交明细（76 笔）+ 逐轮汇总（70 轮）+ 说明</li>
    <li><a href="hybrid_statement.csv">hybrid_statement.csv</a> / <a href="hybrid_rounds.csv">hybrid_rounds.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/hybrid.py、hybrid_statement.py ·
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
  const R=DATA.results;
  document.getElementById("sub").textContent =
    "PB<1.1 时开 50% 仓位、越跌加到 80%；PB≥1.1 时走原来的分位 60% 闸门；30 万本金";

  document.getElementById("banner").innerHTML =
    "<b>结论：加仓在数学上有效，但在这个样本里几乎无处可加。</b>7 个深价值月份的收盘最大回撤只有 0.3%~1.4%，"+
    "所以 3%/6%/9% 的阶梯一次都没触发（结果与不加仓完全相同）；把阶梯细到 0.5%/1%/1.5% 才有 6 笔加仓，"+
    "期末从 "+fmt(R["无加仓"].final)+" 升到 "+fmt(R["加仓0.5_1_1.5pct"].final)+" 元、年化 34.6% → 36.4%，回撤不变。";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(R["加仓0.5_1_1.5pct"].final)+" 元", "总收益 "+pct(R["加仓0.5_1_1.5pct"].final/300000-1)],
    ["年化", pct(R["加仓0.5_1_1.5pct"].cagr_full), "11.74 年（含空仓）"],
    ["最大回撤", pct(R["加仓0.5_1_1.5pct"].ddp), fmt(R["加仓0.5_1_1.5pct"].dd)+" 元"],
    ["轮数 / 笔数", DATA.rounds.length+" / "+DATA.trades.length, "6 笔是加仓"],
    ["深价值轮", DATA.deep_n, "7 轮、全部盈利"],
    ["深价值档最大回撤", "0.3% ~ 1.4%", "远小于加仓阶梯"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#table-main tbody");
  [["无加仓","无加仓"],["加仓 3/6/9%","加仓3_6_9pct"],["加仓 0.5/1/1.5%","加仓0.5_1_1.5pct"]].forEach(function(row){
    const v=R[row[1]];
    const tr=document.createElement("tr");
    if(row[1]==="加仓0.5_1_1.5pct") tr.className="key";
    tr.innerHTML='<th scope="row">'+row[0]+'</th><td>'+DATA.rounds.length+'</td><td>'+DATA.trade_counts[row[1]]+'</td>'+
      '<td>'+fmt(v.final)+'</td><td>'+pct(v.cagr_full)+'</td><td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b45309", points:DATA.eq_fine},
  ]);
  document.getElementById("cap").textContent =
    "两条线在 2020 年后才分开：深价值加仓的机会集中在 2019-2024 年。";

  const db=document.querySelector("#table-deep tbody");
  const entries = new Set(DATA.rounds.map(r=>r.entry));
  DATA.deep_trades.forEach(function(t,i){
    const first = entries.has(t["开仓日"]);
    db.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+t["开仓日"]+'</td><td>'+t["平仓日"]+'</td>'+
      '<td>'+(first?"首仓":"加仓")+'</td><td>'+t["行权价"].toFixed(3)+'</td>'+
      '<td>'+t["组数"]+'</td><td class="pos">'+fmt(t["盈亏"])+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>加仓阶梯是按"收盘价相对开仓价"触发的。</b>深价值 7 轮的实际收盘回撤只有 0.32%~1.36%，所以 3%/6%/9% 的阶梯一次都没触发；细到 0.5%/1%/1.5% 才有 6 笔加仓（2020-04、2020-06、2022-11 两笔、2024-01 两笔）。</li>'+
    '<li><b>效果：</b>期末 '+fmt(R["无加仓"].final)+' → '+fmt(R["加仓0.5_1_1.5pct"].final)+
    ' 元（+17.7%），年化 34.6% → 36.4%，最大回撤不变（42.9%）。加仓的 6 笔合计赚 '+
    fmt(DATA.add_pnl)+' 元，全部盈利。</li>'+
    '<li><b>但这仍然是"事后运气"。</b>深价值月份之所以能加仓成功，是因为它们本来就是底部；7 轮全胜、6 笔加仓全胜，样本量撑不起"越跌越买"的稳健性结论。</li>'+
    '<li><b>风险：</b>加仓把钱投在正在下跌的方向上，属于逆势加仓。真遇到"PB 便宜但继续跌 20%"的行情（历史上的 2018 年就是），越加越亏，回撤会远超 42.9%。</li>'+
    '<li><b>建议：</b>如果要做，加仓上限压到 60%~70%，并把"PB 进一步下跌"（而不是价格下跌）作为加仓条件——用估值而不是价格做逆势判断，逻辑更自洽。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    res = {}
    for key, f in (("无加仓", "hybrid_无加仓.json"), ("加仓3_6_9pct", "hybrid_加仓3_6_9pct.json"),
                   ("加仓0.5_1_1.5pct", "hybrid_加仓0.5_1_1.5pct.json")):
        d = json.load(open(os.path.join(OUT, f), encoding="utf-8"))
        res[key] = {"final": d["final"], "cagr_full": d["cagr_full"], "dd": d["dd"], "ddp": d["ddp"]}
    fine = json.load(open(os.path.join(OUT, "hybrid_加仓0.5_1_1.5pct.json"), encoding="utf-8"))
    base = json.load(open(os.path.join(OUT, "hybrid_无加仓.json"), encoding="utf-8"))
    deep_trades = [t for t in fine["trades"] if t["模式"] == "深价值"]
    add_pnl = sum(t["盈亏"] for t in deep_trades) - sum(t["盈亏"] for t in base["trades"] if t["模式"] == "深价值")
    payload = {"results": res, "rounds": fine["rounds"], "trades": fine["trades"],
               "deep_trades": deep_trades, "deep_n": sum(1 for r in fine["rounds"] if r["mode"] == "深价值"),
               "add_pnl": add_pnl,
               "trade_counts": {"无加仓": len(base["trades"]), "加仓3_6_9pct": len(base["trades"]),
                                "加仓0.5_1_1.5pct": len(fine["trades"])},
               "eq_base": base["equity"], "eq_fine": fine["equity"]}
    # 曲线用月末采样压缩体积
    for k in ("eq_base", "eq_fine"):
        pts = payload[k]
        payload[k] = pts[::2] + [pts[-1]]
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "hybrid_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
