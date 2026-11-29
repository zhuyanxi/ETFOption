# -*- coding: utf-8 -*-
"""Render the martingale backtest report."""
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>跌破翻倍移仓（马丁格尔式）认沽价差回测</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --m:#b91c1c;--d:#b45309;--n:#1f6f8b;--up:#c62828;--down:#2e7d32;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --m:#ff8a8a;--d:#f0a868;--n:#6fc3d9;--up:#ff6b6b;--down:#4ade80}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .rules{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin-top:18px}
  .rules div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .rules b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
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
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
  .warn{border-left:4px solid var(--up)}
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
  <h1>跌破买腿就平仓翻倍 · 马丁格尔式认沽价差</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="rules">
  <div><b>本金 / 费率</b><span>300,000 元 · 2.5 元/张/边</span></div>
  <div><b>初始仓位</b><span>保证金 5% ≈ 15 组（1.5 万）</span></div>
  <div><b>触发条件</b><span>收盘价跌破买腿行权价（买腿变实值）</span></div>
  <div><b>动作</b><span>整体平仓 → 同月重开 ATM/ATM−0.1，组数翻倍</span></div>
  <div><b>上限</b><span>保证金 ≤ 总资金 50%</span></div>
</div>

<h2>结果<span class="hint">2015-03 ~ 2026-11，含手续费</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>和两个对照版本比</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="cmp-h" tabindex="0">
  <table id="table-cmp">
    <caption id="cmp-h">同样的开仓规则和 5% 初始仓位，只改「跌破之后怎么办」</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">期末资金</th><th scope="col">总收益</th>
      <th scope="col">年化</th><th scope="col">最大回撤</th><th scope="col">最大回撤%</th>
      <th scope="col">最差单月</th><th scope="col">最大手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>资金曲线<span class="hint">对数坐标</span></h2>
<figure>
  <div class="legend"><span><i style="background:var(--m)"></i>翻倍移仓（你的规则）</span>
                      <span><i style="background:var(--d)"></i>跌破后按原组数重开</span>
                      <span><i style="background:var(--n)"></i>跌破不动，持有到期</span></div>
  <svg id="chart" role="img" aria-label="三种处理方式的资金曲线" viewBox="0 0 960 380"></svg>
  <figcaption id="cap-eq"></figcaption>
</figure>

<h2>拆开看：移仓月 vs 普通月</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="split-h" tabindex="0">
  <table id="table-split">
    <caption id="split-h">41 个移仓月一共亏了多少，101 个普通月赚了多少</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">移仓月合计</th><th scope="col">移仓月平均</th>
      <th scope="col">普通月合计</th><th scope="col">普通月平均</th><th scope="col">净额</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>案例：2021-02-24 这一轮怎么亏掉 7.3 万</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="case-h" tabindex="0">
  <table id="table-case">
    <caption id="case-h">同一到期月内两次跌破、两次翻倍</caption>
    <thead><tr><th scope="col">日期</th><th scope="col">动作</th><th scope="col">行权价</th>
      <th scope="col">组数</th><th scope="col">标的收盘</th><th scope="col">当次盈亏(元)</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>结论</h2>
<div class="note warn">
  <ol>
    <li><b>翻倍确实提高了收益，但代价更大。</b>末期资金从 39.7 万（不翻倍）提高到 45.5 万，可最大回撤从 9.5 万（23.9%）抬到 16.6 万（35.6%），最差单月从 −1.4 万恶化到 −7.3 万。收益/回撤比基本没变，只是把杠杆放大了。</li>
    <li><b>收益主要来自不跌破的月份。</b>101 个普通月合计 +40.7 万；41 个移仓月合计 −25.2 万。也就是说，移仓的月份整体是亏钱的，翻倍只是让「偶尔反弹」的月份多赚一点，用来填坑。</li>
    <li><b>真正的风险是连续下跌。</b>规则允许 15 → 30 → 60 → 120 → 150 组（50% 上限）。如果行情连续跌破 4~5 档（比如 2015 年 6-8 月、2022 年 3 月那种走势），每一档都要按满仓亏损结账，累计可以吃掉本金的 50%~70%。2021-02 只用两次翻倍就亏掉当月资金的 15.7%。</li>
    <li><b>和固定 30% 仓位的 V2 计划比：</b>那套年化 15.8%、回撤 40.9%；这套年化 3.6%、回撤 35.6%。同样的风险预算，收益差 4 倍多。</li>
    <li><b>如果一定要保留「跌破再进」的思路</b>，建议改成「跌破后按原组数重开、并把新价差往更虚值移」（不加倍），回撤能压到 24%，但收益也只有 32%。</li>
  </ol>
</div>

<footer>
  数据源：510050_options.sqlite · 策略：5% 起始保证金 + 跌破买腿翻倍重开 + 到期内在价值结算 ·
  手续费 2.5 元/张/边 · 本页为单文件离线报告，无外部依赖。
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
function chart(svg, series, labels){
  const W=960,H=380,m={l:70,r:20,t:18,b:34};
  svg.innerHTML="";
  let all=[];
  series.forEach(function(s){s.points.forEach(function(p){all.push(p[1]);});});
  const minV=Math.min.apply(null,all), maxV=Math.max.apply(null,all);
  const lo=Math.log10(minV*0.9), hi=Math.log10(maxV*1.08);
  const y=function(v){return H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  logTicks(minV,maxV).forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor","stroke-opacity":0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=fmt(t);
  });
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
    el("path",{d:d,fill:"none",stroke:s.color,"stroke-width":1.7,"stroke-linejoin":"round"},svg);
  });
}
function render(){
  const M=DATA.martingale, D=DATA.no_double, N=DATA.no_roll;
  document.getElementById("sub").textContent =
    "300,000 元 · 5% 初始保证金（15 组）· 跌破买腿翻倍重开 · 上限 50% · 持有到期 · 手续费 2.5 元/张/边";

  const k=document.getElementById("kpis");
  [
    ["期末资金", fmt(M.final)+" 元", "总收益 " + pct(M.total,1)],
    ["年化", pct(M.cagr), "11.7 年复合"],
    ["最大回撤", fmt(M.max_dd)+" 元", "占峰值 " + pct(M.max_dd_pct)],
    ["最差单月", fmt(M.worst_month)+" 元", "2021-02（两次翻倍后满仓）"],
    ["移仓月份", M.roll_months+" 个", "共 " + M.rounds + " 个月，最长连亏 " + M.max_streak + " 个月"],
    ["最大手数", M.max_lots, "50% 上限 = 150 组"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const tb=document.querySelector("#table-cmp tbody");
  [[ "翻倍移仓（你的规则）", M], ["跌破后按原组数重开", D], ["跌破不动，持有到期", N]].forEach(function(row){
    const v=row[1];
    tb.innerHTML+='<tr><th scope="row">'+row[0]+'</th><td>'+fmt(v.final)+'</td>'+
      '<td class="'+(v.total>=0?"pos":"neg")+'">'+pct(v.total)+'</td><td>'+pct(v.cagr)+'</td>'+
      '<td>'+fmt(v.max_dd)+'</td><td>'+pct(v.max_dd_pct)+'</td>'+
      '<td class="neg">'+fmt(v.worst_month)+'</td><td>'+v.max_lots+'</td></tr>';
  });

  const sb=document.querySelector("#table-split tbody");
  [["翻倍移仓", M], ["原组数重开", D], ["持有到期", N]].forEach(function(row){
    const v=row[1];
    sb.innerHTML+='<tr><th scope="row">'+row[0]+'</th>'+
      '<td class="neg">'+fmt(v.roll_sum)+'</td><td>'+fmt(v.roll_avg)+'</td>'+
      '<td class="pos">'+fmt(v.normal_sum)+'</td><td>'+fmt(v.normal_avg)+'</td>'+
      '<td>'+fmt(v.roll_sum+v.normal_sum)+'</td></tr>';
  });

  const cb=document.querySelector("#table-case tbody");
  DATA.case_trades.forEach(function(t){
    cb.innerHTML+='<tr><td>'+t.date+'</td><td style="text-align:left">'+t.kind+'</td>'+
      '<td>'+(t.K1?t.K1.toFixed(3)+" / "+t.K2.toFixed(3):"–")+'</td>'+
      '<td>'+t.lots+'</td><td>'+t.S.toFixed(3)+'</td>'+
      '<td class="'+(t.pnl>=0?"pos":"neg")+'">'+fmt(t.pnl)+'</td></tr>';
  });

  chart(document.getElementById("chart"),
    [{color:"var(--m)", points:DATA.eq_m}, {color:"var(--d)", points:DATA.eq_d}, {color:"var(--n)", points:DATA.eq_n}],
    DATA.labels);
  document.getElementById("cap-eq").textContent =
    "红线（翻倍）在 2015、2021 年回撤最深，但 2018 年以后的反弹也最猛；蓝线（持有到期）最平。";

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


def stats_for(res):
    ms = [m for m in res["months"] if not m["skipped"]]
    rolled = [m["pnl"] for m in ms if m["rolls"] > 0]
    normal = [m["pnl"] for m in ms if m["rolls"] == 0]
    eq = res["equity"]
    peak, dd, ddp = 0.0, 0.0, 0.0
    for _, v in eq:
        peak = max(peak, v)
        dd = max(dd, peak - v)
        if peak > 0:
            ddp = max(ddp, (peak - v) / peak)
    lots = [t["lots"] for t in res["trades"] if t["kind"] in ("open", "roll_open")]
    cur = best = 0
    for m in ms:
        cur = cur + 1 if m["pnl"] < 0 else 0
        best = max(best, cur)
    total = res["final"] / res["initial"] - 1
    return {
        "final": res["final"], "total": total,
        "cagr": (res["final"] / res["initial"]) ** (1 / 11.74) - 1,
        "max_dd": dd, "max_dd_pct": ddp,
        "worst_month": min(m["pnl"] for m in ms),
        "roll_months": len(rolled), "rounds": len(ms), "max_streak": best,
        "max_lots": max(lots) if lots else 0,
        "roll_sum": sum(rolled), "roll_avg": sum(rolled) / len(rolled) if rolled else 0,
        "normal_sum": sum(normal), "normal_avg": sum(normal) / len(normal) if normal else 0,
    }


def main():
    d = json.load(open(os.path.join(OUT, "martingale.json"), encoding="utf-8"))
    m = stats_for(d["martingale"])
    nd = stats_for(d["no_double"])
    nr = stats_for(d["no_roll"])

    case = [t for t in d["martingale"]["trades"] if t["entry"] == "2021-02-24"]
    case_rows = []
    for t in case:
        kind = {"open": "开仓", "roll_close": "跌破·平仓", "roll_open": "翻倍·重开", "settle": "到期结算"}[t["kind"]]
        case_rows.append({"date": t["date"], "kind": kind, "K1": t["K1"], "K2": t["K2"],
                          "lots": t["lots"], "S": t["S"], "pnl": t["pnl"]})

    eq_m = d["martingale"]["equity"]
    eq_d = d["no_double"]["equity"]
    eq_n = d["no_roll"]["equity"]
    labels = [p[0] for p in eq_m]
    payload = {
        "martingale": m, "no_double": nd, "no_roll": nr,
        "case_trades": case_rows,
        "eq_m": eq_m, "eq_d": eq_d, "eq_n": eq_n, "labels": labels,
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "martingale_report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
