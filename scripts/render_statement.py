# -*- coding: utf-8 -*-
"""Render the dd80 trade statement as an HTML page."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>交割单 · PB&lt;60% + 50% 保证金</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1220px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(20px,3vw,28px);margin:0 0 6px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:16.5px;margin:30px 0 10px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:12px 14px}
  .kpi-label{font-size:12px;color:var(--ink-2)}
  .kpi-value{font-size:19px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:11.5px;color:var(--ink-2)}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:560px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:12.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);white-space:nowrap;padding:8px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child,thead th:nth-child(2){text-align:left}
  tbody td,tbody th{padding:6px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody td.name{text-align:left}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  @container (width < 620px){
    thead{display:none}
    tbody tr{display:block;padding:8px 12px;border-bottom:1px solid var(--line)}
    tbody td,tbody th{display:flex;justify-content:space-between;gap:12px;border:0;padding:2px 0;
      white-space:normal;text-align:right;background:none;position:static}
    tbody td::before,tbody th::before{content:var(--label,"");color:var(--ink-2);font-size:12px}
  }
  footer{margin-top:36px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>交割单 · V2+ 认沽价差 + PB&lt;60% 闸门（50% 保证金 / 1200 手上限）</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、成交明细<span class="hint">共 <span id="n-trades"></span> 笔</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t1" tabindex="0">
  <table id="trades">
    <caption id="t1">每轮 4 笔：卖出开仓、买入开仓、买入平仓、卖出平仓</caption>
    <thead><tr><th scope="col">#</th><th scope="col">成交日</th><th scope="col">合约代码</th>
      <th scope="col">合约名称</th><th scope="col">买卖</th><th scope="col">开平</th>
      <th scope="col">价格</th><th scope="col">数量</th><th scope="col">单位</th>
      <th scope="col">成交金额</th><th scope="col">手续费</th><th scope="col">资金变动</th>
      <th scope="col">轮次</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、逐轮汇总<span class="hint">共 <span id="n-rounds"></span> 轮</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="t2" tabindex="0">
  <table id="rounds">
    <caption id="t2">权利金收入 − 平仓成本 − 手续费 = 该轮盈亏</caption>
    <thead><tr><th scope="col">轮次</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">行权价</th><th scope="col">组数</th><th scope="col">保证金</th>
      <th scope="col">权利金收入</th><th scope="col">平仓成本</th><th scope="col">手续费</th>
      <th scope="col">盈亏</th><th scope="col">平仓后资金</th><th scope="col">收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>三、口径说明</h2>
<div class="note">
  <ul>
    <li>全部按当日收盘价成交，未计滑点；手续费 2.5 元/张/边（1 组 4 笔 = 10 元/轮）。</li>
    <li>保证金按 1,000 元/组固定计算；组数 = min(⌊50% × 开仓资金 ÷ 1,000⌋, 1200)。</li>
    <li>分红调整过的合约（代码带 A、单位 10,000 → 10,265）按调整后的单位与行权价结算，表中"单位"列会显示差异。</li>
    <li>最后一轮 2026-11-25 开仓、2026-11-27 因数据截止提前平仓，不代表完整周期。</li>
    <li>可下载 <a href="dd80_statement.xlsx">dd80_statement.xlsx</a>（含成交明细、逐轮汇总、说明三个工作表）或 <a href="dd80_statement.csv">dd80_statement.csv</a>。</li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite · 本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const fmt = (v,d=2)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=2)=> v==null?"–":(v*100).toFixed(d)+"%";
function render(){
  document.getElementById("sub").textContent =
    "初始 300,000 元 · 70 轮 · 280 笔 · 2015-03-02 ~ 2026-11-27 · 手续费 2.5 元/张/边";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(DATA.final,0)+" 元", "净盈亏 "+fmt(DATA.pnl,0)],
    ["轮数 / 成交笔数", DATA.summary.length+" / "+DATA.trades.length, "每轮 4 笔"],
    ["权利金收入合计", fmt(DATA.total_credit,0), "卖出收取"],
    ["平仓成本合计", fmt(DATA.total_cost,0), "买回支出"],
    ["手续费合计", fmt(DATA.total_fee,0), "2.5 元/张/边"],
    ["净盈亏", fmt(DATA.pnl,0), "占期末 "+pct(DATA.pnl/DATA.final)],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+x[2]+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#trades tbody");
  DATA.trades.forEach(function(t){
    tb.innerHTML+='<tr><th scope="row">'+t["序号"]+'</th><td>'+t["成交日"]+'</td>'+
      '<td class="name">'+t["合约代码"]+'</td><td class="name">'+t["合约名称"]+'</td>'+
      '<td>'+(t["买卖"]==="卖出"?'<span class="neg">卖出</span>':'<span class="pos">买入</span>')+'</td>'+
      '<td>'+t["开平"]+'</td><td>'+t["价格"].toFixed(4)+'</td><td>'+t["数量"]+'</td>'+
      '<td>'+fmt(t["合约单位"],0)+'</td><td>'+fmt(t["成交金额"])+'</td><td>'+fmt(t["手续费"])+'</td>'+
      '<td class="'+(t["资金变动"]>=0?"pos":"neg")+'">'+fmt(t["资金变动"])+'</td><td>'+t["轮次"]+'</td></tr>';
  });
  document.getElementById("n-trades").textContent=DATA.trades.length;

  const rb=document.querySelector("#rounds tbody");
  DATA.summary.forEach(function(s){
    rb.innerHTML+='<tr><th scope="row">'+s["轮次"]+'</th><td>'+s["开仓日"]+'</td><td>'+s["平仓日"]+'</td>'+
      '<td>'+s["行权价"].toFixed(3)+" / "+s["低腿行权价"].toFixed(3)+'</td>'+
      '<td>'+s["组数"]+'</td><td>'+fmt(s["保证金"],0)+'</td><td>'+fmt(s["权利金收入"])+'</td>'+
      '<td>'+fmt(s["平仓成本"])+'</td><td>'+fmt(s["手续费"])+'</td>'+
      '<td class="'+(s["盈亏"]>=0?"pos":"neg")+'">'+fmt(s["盈亏"])+'</td>'+
      '<td>'+fmt(s["平仓后资金"],0)+'</td><td class="'+(s["收益率"]>=0?"pos":"neg")+'">'+pct(s["收益率"])+'</td></tr>';
  });
  document.getElementById("n-rounds").textContent=DATA.summary.length;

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
    d = json.load(open(os.path.join(OUT, "dd80_statement.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    path = os.path.join(OUT, "dd80_statement.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
