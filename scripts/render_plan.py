# -*- coding: utf-8 -*-
"""Render the final trading plan + its backtest."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>30 万资金 · 认沽价差交易计划与回测</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--accent:#8a6d3b;--focus:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--accent:#d4b483;--focus:#93c5fd}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px;letter-spacing:.4px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .rules{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));margin-top:18px}
  .rules div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .rules b{display:block;font-size:12.5px;color:var(--ink-2);font-weight:500;margin-bottom:4px}
  .rules strong{font-size:19px;font-variant-numeric:tabular-nums}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:520px;container-type:inline-size;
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
  .plan{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px}
  .plan ol{margin:6px 0 0;padding-left:20px}
  .plan li{margin:8px 0}
  .plan b{color:var(--ink)}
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
  <h1>30 万资金 · 认沽牛市价差 交易计划与回测</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="rules">
  <div><b>本金</b><strong>300,000 元</strong></div>
  <div><b>手续费</b><strong>2.5 元/张/边</strong></div>
  <div><b>回撤上限</b><strong>50%</strong></div>
  <div><b>保证金/组</b><strong>1,000 元</strong></div>
</div>

<h2>一、计划规则</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="rule-h" tabindex="0">
  <table id="table-rules">
    <caption id="rule-h">按这份规则执行，回测区间 2015-03-02 ~ 2026-11-27</caption>
    <thead><tr><th scope="col">项目</th><th scope="col">规则</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、回测结果<span class="hint">已扣 2.5 元/张/边手续费</span></h2>
<ul class="kpis" id="kpis"></ul>

<h2>资金曲线<span class="hint">对数坐标，逐日盯市</span></h2>
<figure>
  <svg id="chart-equity" role="img" aria-label="计划资金曲线" viewBox="0 0 960 380"></svg>
  <figcaption id="cap-equity"></figcaption>
</figure>

<h2>回撤<span class="hint">相对历史最高资金</span></h2>
<figure>
  <svg id="chart-dd" role="img" aria-label="资金回撤曲线" viewBox="0 0 960 240"></svg>
  <figcaption id="cap-dd"></figcaption>
</figure>

<h2>逐年表现</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="year-h" tabindex="0">
  <table id="table-year">
    <caption id="year-h">年末资金、年度收益、手数</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">年末资金</th><th scope="col">年度收益</th>
      <th scope="col">轮数</th><th scope="col">平均手数</th><th scope="col">最大手数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>三、执行清单</h2>
<div class="plan">
  <ol>
    <li><b>开仓日</b>：每个月的到期日（第四个星期三，遇节假日顺延）14:50~14:57 之间完成，按当日收盘价成交。</li>
    <li><b>合约</b>：取当日挂牌的最近到期月；卖出最接近标的收盘价的那一档认沽（ATM），同时买入行权价低 0.1 元的那一档认沽。</li>
    <li><b>手数</b>：组数 = min(⌊30% × 当前资金 ÷ 1,000⌋, 200)。3.0 万本金时 90 组，45 万时 135 组，66.7 万以后封顶 200 组。</li>
    <li><b>平仓</b>：在该合约到期前第 6 个交易日收盘前平掉两条腿，不等到期、不赚最后一周的 Gamma。</li>
    <li><b>记账</b>：每轮记录开仓日、手数、权利金、保证金占用、平仓日、盈亏；每季度核对一次净值。</li>
  </ol>
</div>

<h2>四、风险与应急预案</h2>
<div class="plan warn">
  <ol id="risk-list"></ol>
</div>

<h2>五、逐轮明细<span class="hint">共 <span id="n-rounds"></span> 轮</span></h2>
<div class="table-wrapper" role="region" aria-labelledby="round-h" tabindex="0">
  <table id="table-rounds">
    <caption id="round-h">每轮开仓资金、手数、盈亏</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓</th><th scope="col">平仓</th>
      <th scope="col">开仓资金</th><th scope="col">手数</th><th scope="col">保证金</th>
      <th scope="col">盈亏(元)</th><th scope="col">平仓后资金</th><th scope="col">单轮收益率</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<footer>
  数据源：510050_options.sqlite · 策略 V2（到期前 6 个交易日平仓）· 手续费 2.5 元/张/边 ·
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
function equityChart(svg, eq, labels){
  const W=960,H=380,m={l:74,r:20,t:18,b:34};
  svg.innerHTML="";
  const vals=eq.map(function(p){return p[1];});
  const lo=Math.log10(Math.min.apply(null,vals)*0.92), hi=Math.log10(Math.max.apply(null,vals)*1.08);
  const y=function(v){return H-m.b-(Math.log10(v)-lo)/(hi-lo)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/labels.length*(W-m.l-m.r);};
  logTicks(Math.min.apply(null,vals),Math.max.apply(null,vals)).forEach(function(t){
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
  const d=eq.map(function(p,j){return (j?"L":"M")+x(j).toFixed(1)+","+y(p[1]).toFixed(1);}).join(" ");
  el("path",{d:d+" L"+x(eq.length-1).toFixed(1)+","+y(1)+" L"+x(0).toFixed(1)+","+y(1)+" Z",
    fill:"var(--accent)","fill-opacity":0.12,stroke:"none"},svg);
  el("path",{d:d,fill:"none",stroke:"var(--accent)","stroke-width":1.8,
    "stroke-linejoin":"round","stroke-linecap":"round"},svg);
}
function ddChart(svg, eq, labels){
  const W=960,H=240,m={l:64,r:20,t:16,b:30};
  svg.innerHTML="";
  let peak=eq[0][1], dds=[];
  eq.forEach(function(p){
    peak=Math.max(peak,p[1]);
    dds.push([p[0],(p[1]-peak)/peak*100]);
  });
  const minV=Math.min.apply(null,dds.map(function(d){return d[1];}));
  const y=function(v){return m.t+(0-v)/(0-minV||1)*(H-m.t-m.b);};
  const x=function(i){return m.l+(i+0.5)/dds.length*(W-m.l-m.r);};
  [0,minV/2,minV].forEach(function(t){
    el("line",{x1:m.l,x2:W-m.r,y1:y(t),y2:y(t),stroke:"currentColor",
      "stroke-opacity":t===0?0.35:0.12,"stroke-width":1},svg);
    const tx=el("text",{x:m.l-8,y:y(t)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=t.toFixed(0)+"%";
  });
  const stepLbl=Math.max(1,Math.round(labels.length/7));
  labels.forEach(function(lab,i){
    const last=i===labels.length-1;
    if(!last && (i%stepLbl!==0 || labels.length-1-i<stepLbl*0.6))return;
    const tx=el("text",{x:last?W-m.r:x(i),y:H-m.b+16,"text-anchor":last?"end":"middle",
      "font-size":11,fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=lab;
  });
  const d=dds.map(function(p,j){return (j?"L":"M")+x(j).toFixed(1)+","+y(p[1]).toFixed(1);}).join(" ");
  el("path",{d:d+" L"+x(dds.length-1).toFixed(1)+","+y(0)+" L"+x(0).toFixed(1)+","+y(0)+" Z",
    fill:"var(--down)","fill-opacity":0.15,stroke:"none"},svg);
  el("path",{d:d,fill:"none",stroke:"var(--down)","stroke-width":1.4},svg);
}
function kpi(label,value,note,cls){
  const li=document.createElement("li");
  li.innerHTML='<div class="kpi-label">'+label+'</div><div class="kpi-value '+(cls||"")+'">'+value+'</div>'+
    '<div class="kpi-note">'+(note||"")+'</div>';
  return li;
}
function render(){
  const S=DATA.stats, R=DATA.rows;
  document.getElementById("sub").textContent =
    "本金 300,000 元 · 保证金 30% 上限 + 200 手上限 · 手续费 2.5 元/张/边 · 回撤上限 50% · "+
    DATA.meta.start+" ~ "+DATA.meta.end;

  const rules=[
    ["开仓日", "每月第四个星期三（到期日）收盘前"],
    ["到期月", "当日最近的到期月"],
    ["组合", "卖出 ATM 认沽 1 张 + 买入低 0.1 元认沽 1 张（价差宽度 0.1 元）"],
    ["手数", "组数 = min(⌊30% × 当前资金 ÷ 1,000⌋, 200)"],
    ["平仓日", "到期前第 6 个交易日收盘"],
    ["手续费", "2.5 元/张/边 × 4 笔/组"],
    ["资金管理", "盈利全部留在账户里复利，不足 1 组时空仓"],
  ];
  const rb=document.querySelector("#table-rules tbody");
  rules.forEach(function(r){
    rb.innerHTML+='<tr><th scope="row">'+r[0]+'</th><td style="text-align:left">'+r[1]+'</td></tr>';
  });

  const k=document.getElementById("kpis");
  var wins=Math.round(S.win_rate*(S.rounds));
  [
    ["期末资金", fmt(S.final)+" 元", "5.6 倍 · "+(S.rounds)+" 轮"],
    ["年化收益", pct(S.cagr), "11.7 年复合"],
    ["最大回撤", pct(S.max_dd_pct), "2018-10 低点；金额最大 2022-10（32.9 万）"],
    ["胜率 / 盈亏比", pct(S.win_rate)+" / "+S.profit_loss_ratio.toFixed(2), "均盈 "+fmt(S.avg_win)+" / 均亏 "+fmt(S.avg_loss)],
    ["单轮最大亏损", fmt(S.max_loss_round)+" 元", "2022-02，200 组满仓"],
    ["累计手续费", fmt(S.total_fee)+" 元", "占毛利 "+pct(S.fee_share)],
    ["平均 / 最大手数", S.lots_avg.toFixed(0)+" / "+S.lots_max, "封顶 200 手"],
    ["最大回撤金额", fmt(S.max_dd)+" 元", "2021-12 → 2022-10"],
  ].forEach(function(x){k.appendChild(kpi(x[0],x[1],x[2]));});

  equityChart(document.getElementById("chart-equity"), DATA.equity, DATA.labels);
  document.getElementById("cap-equity").textContent =
    "300,000 元起步，期末 "+fmt(S.final)+" 元；中途最低 "+fmt(S.min_equity)+" 元（2015-2016 的回撤），"+
    "此后按 30% 资金上限加仓、200 手封顶。";

  ddChart(document.getElementById("chart-dd"), DATA.equity, DATA.labels);
  document.getElementById("cap-dd").textContent =
    "最大回撤 "+pct(S.max_dd_pct)+"（"+S.dd_pct_peak_at+" 高点 → "+S.dd_pct_at+" 低点）；"+
    "金额最大的一次是 "+fmt(S.max_dd)+" 元（"+S.dd_peak_at+" → "+S.dd_at+"）。";

  const yb=document.querySelector("#table-year tbody");
  Object.keys(S.yearly).forEach(function(y){
    const v=S.yearly[y];
    yb.innerHTML+='<tr><th scope="row">'+y+'</th><td>'+fmt(v.cap_end)+'</td>'+
      '<td class="'+(v.ret>=0?"pos":"neg")+'">'+pct(v.ret)+'</td>'+
      '<td>'+v.rounds+'</td><td>'+v.lots_avg.toFixed(1)+'</td><td>'+v.lots_max+'</td></tr>';
  });

  const risk=[
    "单轮最大亏损：0.1 元价差最大亏约 700~760 元/组。30% 仓位上限 = 单轮最坏亏掉资金的 21%~23%；200 手封顶后单轮最大亏损约 15 万元。",
    "历史最大回撤 "+pct(S.max_dd_pct)+"，距离 50% 的上限还有约 9 个百分点。若实盘回撤超过 45%，把仓位上限临时降到 15%，等回撤修复到 20% 以内再恢复 30%。",
    "连续 3 轮出现满仓亏损（约 -20% 以上）时暂停 1 个月，复核：标的波动率是否结构性抬升、价差宽度是否仍适配当前 ETF 价格。",
    "流动性：200 手 = 每条腿 200 张。2021 年以后 ATM 合约日成交量在数万张量级，占比 <1%；但 2015-2017 年成交量小得多，当年手数也只有 90~160 手，需分批下单。",
    "执行偏差：回测只扣了手续费，没扣滑点。按每条腿 0.0005 元/份的滑点（约 5 元/张）做压力测试，全周期再多付 44 万元，期末资金从 167 万降到 108 万、年化 15.8% → 11.5%、最大回撤 40.9% → 45.1%——仍在 50% 以内，但安全垫只剩 5 个百分点。实盘建议用限价单/分批，把单腿滑点控制在 0.0005 元以内。",
  ];
  const rl=document.getElementById("risk-list");
  risk.forEach(function(t){ rl.innerHTML+='<li>'+t+'</li>'; });

  const tb=document.querySelector("#table-rounds tbody");
  R.forEach(function(r,i){
    tb.innerHTML+='<tr><th scope="row">'+(i+1)+'</th><td>'+r.entry+'</td><td>'+r.exit+'</td>'+
      '<td>'+fmt(r.cap_before)+'</td><td>'+r.lots+'</td><td>'+fmt(r.margin)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td><td>'+fmt(r.cap_after)+'</td>'+
      '<td class="'+(r.ret>=0?"pos":"neg")+'">'+pct(r.ret)+'</td></tr>';
  });
  document.getElementById("n-rounds").textContent=R.length;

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
    d = json.load(open(os.path.join(OUT, "plan_compare.json"), encoding="utf-8"))
    run = d["v2_lot200"]
    s = run["stats"]
    rows = run["rows"]
    eq = run["equity"]
    pnls = [r["pnl"] for r in rows]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    s = dict(s)
    s["win_rate"] = len(wins) / len(pnls)
    s["avg_win"] = sum(wins) / len(wins)
    s["avg_loss"] = sum(losses) / len(losses)
    s["profit_loss_ratio"] = s["avg_win"] / abs(s["avg_loss"])
    s["fee_share"] = s["total_fee"] / (s["final"] - s["initial"] + s["total_fee"])

    stress = {}
    try:
        st = json.load(open(os.path.join(OUT, "plan_stress.json"), encoding="utf-8"))
        stress = {"final": st["fee7.5"]["stats"]["final"], "cagr": st["fee7.5"]["stats"]["cagr"],
                  "dd_pct": st["fee7.5"]["stats"]["max_dd_pct"],
                  "total_fee": st["fee7.5"]["stats"]["total_fee"]}
    except FileNotFoundError:
        pass

    payload = {
        "meta": {"start": "2015-03-02", "end": "2026-11-27"},
        "stats": s,
        "stress": stress,
        "rows": rows,
        "equity": eq,
        "labels": [p[0] for p in eq],
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, "trading_plan_300k.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
