# -*- coding: utf-8 -*-
"""Render 开仓权利金获得额 报告 (ECharts 内联)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
ECHARTS = os.path.join(ROOT, "assets", "echarts.min.js")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>plan_pb60 每轮「开仓权利金获得额」</title>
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
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  .chart{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:8px}
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:620px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12.5px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ul{margin:6px 0 0;padding-left:20px}
  .note li{margin:6px 0}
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
  <h1>每轮「开仓权利金获得额」</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、逐轮折线<span class="hint">单位：元/份（×10,000 = 每组权利金）</span></h2>
<div class="chart"><div id="line" style="height:380px"></div></div>

<h2>二、分布直方图<span class="hint">0.002 元一档</span></h2>
<div class="chart"><div id="hist" style="height:320px"></div></div>

<h2>三、逐年均值<span class="hint">权利金水平随 IV 变化</span></h2>
<div class="chart"><div id="year" style="height:300px"></div></div>

<h2>四、逐轮明细</h2>
<div class="table-wrapper" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">开仓权利金获得额 = ATM开仓价 − ATM−0.1开仓价</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">ATM 开仓价</th><th scope="col">ATM−0.1 开仓价</th>
      <th scope="col">开仓权利金获得额</th><th scope="col">元/组</th><th scope="col">占宽度</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、统计口径</h2>
<div class="note">
  <ul>
    <li><b>开仓权利金获得额</b> = ATM 开仓价 − ATM−0.1 开仓价，即卖出价差时每份期权收到的净权利金；乘以 10,000 份就是每组的权利金收入。</li>
    <li>数据取自 plan_pb60 的 70 轮持仓（PB 5 年分位 &lt; 60% 才开仓，到期前 6 个交易日平仓）。</li>
    <li>策略带「权利金/宽度 ≥ 30%」的过滤，所以这个值天然 ≥ 0.030 元（占 0.1 元宽度的 30%）。</li>
    <li>本页是「开仓时收多少」，不含平仓成本；每轮最终赚多少见 [profit_gap.html](profit_gap.html) 的「盈利价差额」。</li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite · 脚本 scripts/entry_premium.py · 图表：Apache ECharts（已内联，离线可用）·
  本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>__ECHARTS__</script>
<script>
const DATA = __PAYLOAD__;
const fmt = (v,d=4)=> v==null?"–":v.toFixed(d);
const pct = (v,d=1)=> (v*100).toFixed(d)+"%";
function render(){
  const S=DATA.stats, R=DATA.rows;
  document.getElementById("sub").textContent =
    "plan_pb60 的 "+S.n+" 轮持仓，每轮开仓时卖出价差收到多少权利金（元/份）";

  const k=document.getElementById("kpis");
  [
    ["轮数", S.n, "全部有成交"],
    ["均值", fmt(S.mean), "元/份 ≈ "+Math.round(S.avg_yuan)+" 元/组"],
    ["中位数", fmt(S.median), "元/份"],
    ["标准差", fmt(S.std), "分布很集中"],
    ["最小 / 最大", fmt(S.min)+" / "+fmt(S.max), "元/份"],
    ["占宽度", pct(S.ratio_mean), pct(S.ratio_min)+" ~ "+pct(S.ratio_max)],
    ["p10 / p90", fmt(S.p10)+" / "+fmt(S.p90), "分位"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const ink2 = isDark ? "#a8a79f" : "#5b5b57";
  const c1 = isDark ? "#6fc3d9" : "#1f6f8b";
  const gridColor = isDark ? "#33322e" : "#e6e5e0";

  const line = echarts.init(document.getElementById("line"), null, {renderer:"svg"});
  line.setOption({
    grid:{left:64,right:24,top:28,bottom:58},
    tooltip:{trigger:"axis", formatter:function(ps){
      const r=DATA.rows[ps[0].dataIndex];
      return r["开仓日"]+"<br/>ATM 开仓："+r["ATM开仓"].toFixed(4)+
             "<br/>ATM−0.1 开仓："+r["ATM-0.1开仓"].toFixed(4)+
             "<br/>权利金获得额：<b>"+r["开仓权利金获得额"].toFixed(4)+"</b>（"+Math.round(r["开仓权利金(元/组)"]).toLocaleString()+" 元/组）";
    }},
    xAxis:{type:"category", data:R.map(r=>r["开仓日"]),
      axisLabel:{color:ink2,fontSize:10,rotate:32,interval:Math.floor(R.length/9)},
      axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"元/份", nameTextStyle:{color:ink2}, min:0.028, max:0.058,
      axisLabel:{color:ink2,fontSize:11,formatter:v=>v.toFixed(3)},
      splitLine:{lineStyle:{color:gridColor}}},
    series:[{
      type:"line", data:R.map(r=>r["开仓权利金获得额"]), symbolSize:5,
      lineStyle:{color:c1,width:1.6}, itemStyle:{color:c1},
      areaStyle:{color:c1,opacity:0.08},
      markLine:{silent:true,symbol:"none",
        data:[{yAxis:0.03,label:{formatter:"30% 过滤线 0.030",color:"#c62828",position:"insideStartTop"},
               lineStyle:{color:"#c62828",type:"dashed"}},
              {yAxis:S.mean,label:{formatter:"均值 "+S.mean.toFixed(4),color:"#2563eb",position:"insideStartBottom"},
               lineStyle:{color:"#2563eb",type:"dotted"}}]},
    }],
  });

  const hist = echarts.init(document.getElementById("hist"), null, {renderer:"svg"});
  hist.setOption({
    grid:{left:56,right:24,top:28,bottom:52},
    tooltip:{trigger:"axis"},
    xAxis:{type:"category", data:DATA.hist.map(h=>h.lo.toFixed(3)),
      name:"开仓权利金获得额（元/份）", nameLocation:"middle", nameGap:30, nameTextStyle:{color:ink2,fontSize:11},
      axisLabel:{color:ink2,fontSize:10,interval:0,rotate:30}, axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"轮数", nameTextStyle:{color:ink2},
      axisLabel:{color:ink2,fontSize:11}, splitLine:{lineStyle:{color:gridColor}}},
    series:[{type:"bar", barWidth:"68%", label:{show:true,position:"top",fontSize:10,color:ink2},
      data:DATA.hist.map(h=>({value:h.n,itemStyle:{color:c1}}))}],
  });

  const ych = echarts.init(document.getElementById("year"), null, {renderer:"svg"});
  ych.setOption({
    grid:{left:64,right:24,top:28,bottom:36},
    tooltip:{trigger:"axis"},
    xAxis:{type:"category", data:DATA.yearly.map(y=>y.year), axisLabel:{color:ink2,fontSize:11},
      axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"元/份", nameTextStyle:{color:ink2}, min:0.02,
      axisLabel:{color:ink2,fontSize:11,formatter:v=>v.toFixed(3)}, splitLine:{lineStyle:{color:gridColor}}},
    series:[{type:"bar", barWidth:"55%",
      label:{show:true,position:"top",fontSize:10,color:ink2,formatter:p=>p.value.toFixed(4)},
      data:DATA.yearly.map(y=>({value:+y.mean.toFixed(4),itemStyle:{color:c1}}))}],
  });

  const tb=document.querySelector("#table-main tbody");
  R.forEach(function(r){
    tb.innerHTML+='<tr><th scope="row">'+r["轮次"]+'</th><td>'+r["开仓日"]+'</td><td>'+r["平仓日"]+'</td>'+
      '<td>'+fmt(r["ATM开仓"])+'</td><td>'+fmt(r["ATM-0.1开仓"])+'</td>'+
      '<td>'+fmt(r["开仓权利金获得额"])+'</td>'+
      '<td>'+Math.round(r["开仓权利金(元/组)"]).toLocaleString("zh-CN")+'</td>'+
      '<td>'+pct(r["占宽度比例"])+'</td></tr>';
  });

  window.addEventListener("resize", function(){ line.resize(); hist.resize(); ych.resize(); });
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "entry_premium.json"), encoding="utf-8"))
    js = open(ECHARTS, encoding="utf-8").read()
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    html = html.replace("<script>__ECHARTS__</script>", "<script>" + js + "</script>")
    path = os.path.join(OUT, "entry_premium.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
