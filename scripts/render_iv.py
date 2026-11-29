# -*- coding: utf-8 -*-
"""Render the implied-volatility data page (QVIX + self-built ATM IV)."""
import json
import os
import sqlite3
import statistics as st
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "510050_options.sqlite")
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>50ETF 期权隐含波动率（QVIX 与自建 ATM IV）</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --q:#64748b;--a:#b45309;--up:#c62828;--down:#2e7d32;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --q:#94a3b8;--a:#f0a868;--up:#ff6b6b;--down:#4ade80}}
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
  .kpi-value{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-value.sm{font-size:16px}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .legend{display:flex;gap:18px;font-size:12.5px;color:var(--ink-2);padding:2px 4px 6px;flex-wrap:wrap}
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
  <h1>50ETF 期权隐含波动率 · QVIX 与自建 ATM IV</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>走势<span class="hint">单位：年化波动率（%）</span></h2>
<figure>
  <div class="legend"><span><i style="background:var(--q)"></i>QVIX（模型无关的 30 日波动率指数）</span>
                      <span><i style="background:var(--a)"></i>自建 30 日 ATM 隐含波动率</span></div>
  <svg id="chart" role="img" aria-label="隐含波动率走势对比" viewBox="0 0 960 380"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>逐年统计<span class="hint">自建 30 日 ATM 隐含波动率</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="y-h" tabindex="0">
  <table id="table-year">
    <caption id="y-h">年均、最高、最低与年末水平</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">年均</th><th scope="col">年内最高</th>
      <th scope="col">年内最低</th><th scope="col">波动率区间（当年）</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>说明</h2>
<div class="note">
  <ol>
    <li><b>上证50指数本身没有期权</b>，国内只有上证50ETF（510050）的期权。所以「上证50 的 IV」实际指 50ETF 期权的隐含波动率。</li>
    <li><b>QVIX</b> 是第三方（期权论坛）编制的波动率指数，口径类似 VIX：取虚值认购/认沽，按 30 天固定期限做方差插值，等于「方差互换率」，含偏斜溢价，所以通常比 ATM IV 高 1 个百分点左右。数据 2015-02-09 起，但源站有 5~7 天延迟（本次最后一根 2026-11-18）。</li>
    <li><b>自建 ATM IV</b> 是从我们库里的全链期权收盘价反解：取最近两个有效到期月的平值行权价，同时用该行权价的认购和认沽解 Black-Scholes（r=0），再按方差插值到 30 天。覆盖 2015-02-12 ~ 2026-11-27，几乎每个交易日都有。</li>
    <li><b>两者相关性 0.973</b>，水平差 −1.2 个百分点（自建更低，符合 ATM 与偏斜加权指数的关系）。做策略时，若只需要「IV 高不高」，用自建序列更及时；若要一个市场公认的指数，用 QVIX。</li>
    <li><b>数据落地</b>：数据库新增两张表 <code>iv_qvix</code>（date, open/high/low/close）与 <code>iv_atm</code>（date, iv30, 近月/次近月期限与 IV），另有 <code>raw/qvix_daily.csv</code> 与 <code>raw/iv_atm_30d.csv</code>。</li>
    <li><b>异常点</b>：QVIX 源站用的是带公式的表格导出，个别日子会跳变（例如 2026-03-23 QVIX 42.2% 而同日 ATM IV 24.9%；2015 年股灾期间两者差 30 个百分点以上，那是真实的期限结构差异）。做信号时建议用自建序列，或对 QVIX 做 ±20% 的日间跳变过滤。</li>
  </ol>
</div>

<footer>
  数据源：QVIX 来自 optbbs；ATM IV 由 510050_options.sqlite 的期权日线反解 ·
  本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v,d=2)=> v==null?"–":v.toFixed(d);
function el(tag,attrs,parent){
  const n=document.createElementNS(NS,tag);
  for(const k in attrs)n.setAttribute(k,attrs[k]);
  if(parent)parent.appendChild(n);
  return n;
}
function chart(svg, series){
  const W=960,H=380,m={l:60,r:20,t:18,b:34};
  svg.innerHTML="";
  const labels=series[0].points.map(function(p){return p[0];});
  let all=[];
  series.forEach(function(s){s.points.forEach(function(p){all.push(p[1]);});});
  const lo=0, hi=Math.max.apply(null,all)*1.05;
  const y=function(v){return H-m.b-v/hi*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  for(let t=0;t<=hi;t+=10){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t.toFixed(0)+"%";
  }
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
    el("path",{d:d,fill:"none",stroke:s.color,"stroke-width":1.5,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  document.getElementById("sub").textContent =
    "QVIX " + DATA.qvix[0][0] + " ~ " + DATA.qvix[DATA.qvix.length-1][0] +
    " · 自建 ATM IV " + DATA.atm[0][0] + " ~ " + DATA.atm[DATA.atm.length-1][0] +
    " · 共 " + DATA.atm.length + " 个交易日";

  const k=document.getElementById("kpis");
  [
    ["最新 30 日 ATM IV", fmt(DATA.latest.atm)+"%", "QVIX 最新 " + fmt(DATA.latest.qvix) + "%（延迟）"],
    ["历史均值 / 中位", fmt(DATA.stats.mean)+"% / "+fmt(DATA.stats.median)+"%", "2015-02 以来"],
    ["p10 / p90", fmt(DATA.stats.p10)+"% / "+fmt(DATA.stats.p90)+"%", "波动率的分位区间"],
    ["历史最高", fmt(DATA.stats.max)+"%", DATA.stats.max_date],
    ["历史最低", fmt(DATA.stats.min)+"%", DATA.stats.min_date],
    ["与 QVIX 相关性", DATA.stats.corr.toFixed(3), "水平差 " + fmt(DATA.stats.diff) + "pp"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value'+(x[1].length>9?" sm":"")+'">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  chart(document.getElementById("chart"), [
    {color:"var(--q)", points:DATA.qvix},
    {color:"var(--a)", points:DATA.atm.map(function(d){return [d[0], d[1]*100];})},
  ]);
  document.getElementById("cap").textContent =
    "灰线 QVIX、橙线自建 ATM IV；两条线在 2015 股灾、2018 年初、2020 年 3 月、2022 年 3 月的波动高峰同步抬升，"+
    "相关性 " + DATA.stats.corr.toFixed(3) + "。";

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(r){
    yb.innerHTML+='<tr><th scope="row">'+r.year+'</th><td>'+fmt(r.mean,1)+'%</td>'+
      '<td>'+fmt(r.max,1)+'%</td><td>'+fmt(r.min,1)+'%</td>'+
      '<td>'+fmt(r.min,1)+'% ~ '+fmt(r.max,1)+'%</td></tr>';
  });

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
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    atm = [(r["trade_date"], r["iv30"]) for r in con.execute("SELECT * FROM iv_atm ORDER BY trade_date")]
    qvix = [(r["trade_date"], r["close"]) for r in con.execute("SELECT * FROM iv_qvix ORDER BY trade_date")]
    con.close()

    vals = sorted(v for _, v in atm)
    qmap = dict(qvix)
    common = [d for d, _ in atm if d in qmap]
    mq = sum(qmap[d] / 100 for d in common) / len(common)
    ma = sum(dict(atm)[d] for d in common) / len(common)
    dq = [(qmap[d] / 100 - mq, dict(atm)[d] - ma) for d in common]
    cov = sum(a * b for a, b in dq) / len(common)
    sdq = (sum(a * a for a, _ in dq) / len(common)) ** 0.5
    sda = (sum(b * b for _, b in dq) / len(common)) ** 0.5
    corr = cov / (sdq * sda)

    yearly = defaultdict(list)
    for d, v in atm:
        yearly[d[:4]].append((d, v))
    yearly_rows = []
    for y in sorted(yearly):
        vs = [v for _, v in yearly[y]]
        yearly_rows.append({"year": y, "mean": st.mean(vs) * 100, "max": max(vs) * 100,
                            "min": min(vs) * 100})

    imax = max(atm, key=lambda x: x[1])
    imin = min(atm, key=lambda x: x[1])
    payload = {
        "qvix": [[d, v] for d, v in qvix],
        "atm": [[d, v] for d, v in atm],
        "yearly": yearly_rows,
        "latest": {"atm": atm[-1][1] * 100, "qvix": qvix[-1][1]},
        "stats": {
            "mean": ma * 100, "median": st.median([v for _, v in atm]) * 100,
            "p10": vals[int(len(vals) * 0.1)] * 100, "p90": vals[int(len(vals) * 0.9)] * 100,
            "max": imax[1] * 100, "max_date": imax[0],
            "min": imin[1] * 100, "min_date": imin[0],
            "corr": corr, "diff": (ma - mq) * 100,
        },
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "iv_report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
