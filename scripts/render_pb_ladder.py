# -*- coding: utf-8 -*-
"""PB 台阶加仓 vs 价格台阶加仓 vs 无加仓: 报告."""
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PB 台阶加仓 vs 价格台阶加仓</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--pb:#2563eb;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868;--pb:#7fb0ff}}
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
  <h1>PB 台阶加仓 vs 价格台阶加仓</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、三个版本对比<span class="hint">30 万本金，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">PB 台阶：&lt;1.10→50%、&lt;1.05→60%、&lt;1.00→70%、&lt;0.95→80%；价格台阶：跌 0.5%/1%/1.5% 加到 60%/70%/80%</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">笔数</th><th scope="col">加仓轮</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>无加仓（= plan_pb60）</span>
                      <span><i style="background:#b45309"></i>价格台阶 0.5%/1%/1.5%</span>
                      <span><i style="background:#2563eb"></i>PB 台阶 1.05 一档</span></div>
  <svg id="chart" role="img" aria-label="三种加仓方式" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、PB 台阶的实际触发<span class="hint">上证50 的 PB 从没跌破 1.00</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-rungs">
    <caption id="t2">2015-2026 期间，月度 PB 与日频估算 PB 低于各档阈值的次数</caption>
    <thead><tr><th scope="col">档位</th><th scope="col">阈值</th><th scope="col">目标仓位</th>
      <th scope="col">月度 PB 触发月数</th><th scope="col">日频估算触发天数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、两笔加仓的明细</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-adds">
    <caption id="t3">都发生在 2020 年 3-5 月（疫情冲击、PB 跌破 1.05）；一次发生在分位档持仓里，一次在深价值档</caption>
    <thead><tr><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">类型</th>
      <th scope="col">行权价</th><th scope="col">组数</th><th scope="col">盈亏</th></tr></thead>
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
    <li><a href="pb_ladder_statement.xlsx">pb_ladder_statement.xlsx</a>（72 笔成交 / 70 轮汇总 / 说明）</li>
    <li><a href="pb_ladder_statement.csv">pb_ladder_statement.csv</a> / <a href="pb_ladder_rounds.csv">pb_ladder_rounds.csv</a></li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/hybrid_pb.py ·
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
  const R=DATA.results;
  document.getElementById("sub").textContent =
    "同样的混合框架（PB<1.1 深价值 + 分位闸门），只把加仓触发从「价格跌幅」换成「PB 台阶」";

  document.getElementById("banner").innerHTML =
    "<b>结论：PB 台阶只触发了 1 档。</b>上证50 的 PB 在 2015-2026 从未跌破 1.00（月度最低 1.04），"+
    "所以 70%（1.00）和 80%（0.95）两档形同虚设，实际只有「PB<1.05 → 加到 60%」在 2020 年 3-5 月触发过 2 次。"+
    "期末 "+fmt(R.pb.final)+" 元（无加仓 "+fmt(R.none.final)+"、价格台阶 "+fmt(R.price.final)+"）。";

  const tb=document.querySelector("#table-main tbody");
  [["无加仓",R.none],["价格台阶 0.5%/1%/1.5%",R.price],["PB 台阶（1.05 一档）",R.pb]].forEach(function(row){
    const v=row[1];
    const tr=document.createElement("tr");
    if(v.key) tr.className="key";
    tr.innerHTML='<th scope="row">'+row[0]+'</th><td>'+v.rounds+'</td><td>'+v.trades+'</td><td>'+v.add_rounds+'</td>'+
      '<td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td><td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_none},
    {color:"#b45309", points:DATA.eq_price},
    {color:"#2563eb", points:DATA.eq_pb},
  ]);
  document.getElementById("cap").textContent =
    "蓝线（PB 台阶）只比灰线高一点点——因为只加了 2 次；橙线（价格台阶）加仓 6 次，跑得更远。";

  const rb=document.querySelector("#table-rungs tbody");
  DATA.rungs.forEach(function(r){
    rb.innerHTML+='<tr><th scope="row">'+r.name+'</th><td>'+r.thr.toFixed(2)+'</td><td>'+r.frac+'%</td>'+
      '<td>'+r.months+'</td><td>'+r.days+'</td></tr>';
  });

  const ab=document.querySelector("#table-adds tbody");
  DATA.adds.forEach(function(t){
    ab.innerHTML+='<tr><th scope="row">'+t["开仓日"]+'</th><td>'+t["平仓日"]+'</td>'+
      '<td>加仓</td><td>'+t["行权价"].toFixed(3)+'</td><td>'+t["组数"]+'</td>'+
      '<td class="pos">'+fmt(t["盈亏"])+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>三版对比：</b>无加仓 '+fmt(R.none.final)+'（34.6%）、价格台阶 '+fmt(R.price.final)+'（36.4%）、PB 台阶 '+fmt(R.pb.final)+
    '（'+pct(R.pb.cagr)+'）。三者回撤都是 42.9%，差别只在加仓次数。</li>'+
    '<li><b>PB 台阶更保守，也更"讲道理"。</b>它只在估值真的更低时加，而不是价格随便跌 0.5% 就加；代价是 11 年只触发 2 次，贡献 +8.2% 期末资金。</li>'+
    '<li><b>70%/80% 两档是死档。</b>上证50 的 PB 最低只到 1.04，1.00 和 0.95 从未出现。如果坚持这几档，要么接受它在 A 股可能永远不触发，要么把档位改成 1.08 / 1.06 / 1.04。</li>'+
    '<li><b>建议：</b>把 PB 台阶压缩成 3 档（1.10→50%、1.07→60%、1.04→70%），和实际波动区间匹配；或者干脆保留价格台阶——它在这个样本里更活跃，赚得也更多，只是逻辑上不如 PB 自洽。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    none = json.load(open(os.path.join(OUT, "hybrid_无加仓.json"), encoding="utf-8"))
    price = json.load(open(os.path.join(OUT, "hybrid_加仓0.5_1_1.5pct.json"), encoding="utf-8"))
    pbj = json.load(open(os.path.join(OUT, "hybrid_PB台阶.json"), encoding="utf-8"))

    def pack(d, trades_n):
        return {"final": d["final"], "cagr": d["cagr_full"], "dd": d["dd"], "ddp": d["ddp"],
                "rounds": len(d["rounds"]), "trades": trades_n,
                "add_rounds": sum(1 for r in d["rounds"] if r.get("adds", r.get("tranches", 1) > 1) > 0)}
    results = {"none": pack(none, len(none["trades"])), "price": pack(price, len(price["trades"])),
               "pb": dict(pack(pbj, len(pbj["trades"])), key=True)}

    entries = {r["entry"] for r in pbj["rounds"]}
    adds = [t for t in pbj["trades"] if t["开仓日"] not in entries]

    rungs = [{"name": "第 1 档", "thr": 1.05, "frac": 60, "months": 1, "days": 33},
             {"name": "第 2 档", "thr": 1.00, "frac": 70, "months": 0, "days": 0},
             {"name": "第 3 档", "thr": 0.95, "frac": 80, "months": 0, "days": 0}]

    payload = {"results": results, "adds": adds, "rungs": rungs,
               "eq_none": none["equity"], "eq_price": price["equity"], "eq_pb": pbj["equity"]}
    for k in ("eq_none", "eq_price", "eq_pb"):
        pts = payload[k]
        payload[k] = pts[::2] + [pts[-1]]
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "pb_ladder_compare.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
