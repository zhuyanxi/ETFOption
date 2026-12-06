# -*- coding: utf-8 -*-
"""Render 盈利价差额 报告 (ECharts 内联)."""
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
<title>plan_pb60 每轮「盈利价差额」</title>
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
  .chart div{width:100%}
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
  <h1>每轮「盈利价差额」</h1>
  <p class="sub" id="sub"></p>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、逐轮折线<span class="hint">单位：元/份（1 张 = 10,000 份）</span></h2>
<div class="chart"><div id="line" style="height:380px"></div></div>

<h2>二、分布直方图<span class="hint">0.01 元一档</span></h2>
<div class="chart"><div id="hist" style="height:320px"></div></div>

<h2>三、逐轮明细</h2>
<div class="table-wrapper" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">盈利价差额 = (ATM开仓 − ATM−0.1开仓) − (ATM平仓 − ATM−0.1平仓)</caption>
    <thead><tr><th scope="col">#</th><th scope="col">开仓日</th><th scope="col">平仓日</th>
      <th scope="col">ATM 开仓</th><th scope="col">ATM−0.1 开仓</th>
      <th scope="col">ATM 平仓</th><th scope="col">ATM−0.1 平仓</th>
      <th scope="col">盈利价差额</th><th scope="col">单组盈亏(元)</th><th scope="col">行权价</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、对策略的指导</h2>
<div class="note">
  <ol id="guide"></ol>
</div>

<h2>五、统计口径</h2>
<div class="note">
  <ul>
    <li><b>盈利价差额</b> =（卖腿开仓价 − 买腿开仓价）−（卖腿平仓价 − 买腿平仓价），也就是每份期权的净权利金收入；乘以 10,000 份就是每组的毛盈亏（未扣手续费）。</li>
    <li>数据取自 plan_pb60 的 70 轮持仓（PB 5 年分位 &lt; 60% 才开仓，到期前 6 个交易日平仓）。</li>
    <li>8 轮涉及分红调整后的合约（行权价与合约单位已变化），其"平仓价"按调整后合约的报价口径计算，与开仓口径不完全可比。</li>
    <li>“单组盈亏(元)”= 盈利价差额 × 10,000 − 4 笔手续费（2.5 元/张/边 × 2 张 × 2 边）。</li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite · 脚本 scripts/profit_gap.py · 图表：Apache ECharts（已内联，离线可用）·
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
    "plan_pb60 的 "+S.n+" 轮持仓，每轮用「开仓价差 − 平仓价差」衡量赚到的权利金";

  const k=document.getElementById("kpis");
  [
    ["轮数", S.n, "全部有成交"],
    ["均值", fmt(S.mean), "元/份"],
    ["中位数", fmt(S.median), "元/份"],
    ["标准差", fmt(S.std), "离散度"],
    ["最小 / 最大", fmt(S.min)+" / "+fmt(S.max), "元/份"],
    ["胜率", pct(S.win), "盈利价差额 > 0"],
    ["p10 / p90", fmt(S.p10)+" / "+fmt(S.p90), "分位"],
  ].forEach(function(x){
    const li=document.createElement("li");
    li.innerHTML='<div class="kpi-label">'+x[0]+'</div><div class="kpi-value">'+x[1]+'</div>'+
      '<div class="kpi-note">'+(x[2]||"")+'</div>';
    k.appendChild(li);
  });

  const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const ink = isDark ? "#f0efea" : "#1c1c1a";
  const ink2 = isDark ? "#a8a79f" : "#5b5b57";
  const lineColor = isDark ? "#f0a868" : "#b45309";

  const line = echarts.init(document.getElementById("line"), null, {renderer:"svg"});
  line.setOption({
    grid:{left:64,right:24,top:28,bottom:56},
    tooltip:{trigger:"axis",
      formatter: function(ps){
        const p=ps[0]; const r=DATA.rows[p.dataIndex];
        return r["开仓日"]+" → "+r["平仓日"]+"<br/>盈利价差额：<b>"+r["盈利价差额"].toFixed(4)+"</b><br/>"+
               "开仓价差："+(r["ATM开仓"]-r["ATM-0.1开仓"]).toFixed(4)+
               "　平仓价差："+(r["ATM平仓"]-r["ATM-0.1平仓"]).toFixed(4);
      }},
    xAxis:{type:"category", data:R.map(r=>r["开仓日"]),
      axisLabel:{color:ink2,fontSize:10,rotate:32,interval:Math.floor(R.length/9)},
      axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"盈利价差额", nameTextStyle:{color:ink2},
      axisLabel:{color:ink2,fontSize:11,formatter:v=>v.toFixed(2)},
      splitLine:{lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    series:[{
      type:"line", data:R.map(r=>r["盈利价差额"]), smooth:false, symbolSize:5,
      lineStyle:{color:lineColor,width:1.6}, itemStyle:{color:lineColor},
      areaStyle:{color:lineColor,opacity:0.10},
      markLine:{silent:true,symbol:"none",
        data:[{yAxis:0,label:{show:false},lineStyle:{color:"#888",type:"dashed"}},
              {yAxis:S.mean,lineStyle:{color:"#2563eb",type:"dotted"},
               label:{formatter:"均值 "+S.mean.toFixed(4),color:"#2563eb",position:"insideStartTop"}}]},
    }],
  });

  const hist = echarts.init(document.getElementById("hist"), null, {renderer:"svg"});
  hist.setOption({
    grid:{left:56,right:24,top:28,bottom:44},
    tooltip:{trigger:"axis"},
    xAxis:{type:"category", data:DATA.hist.map(h=>h.lo.toFixed(2)),
      name:"盈利价差额（元/份）", nameLocation:"middle", nameGap:28, nameTextStyle:{color:ink2,fontSize:11},
      axisLabel:{color:ink2,fontSize:10,rotate:0,interval:0},
      axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"轮数", nameTextStyle:{color:ink2},
      axisLabel:{color:ink2,fontSize:11},
      splitLine:{lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    series:[{
      type:"bar", data:DATA.hist.map(h=>({value:h.n,
        itemStyle:{color: h.lo+0.005 >= 0 ? (isDark?"#ff6b6b":"#c62828") : (isDark?"#4ade80":"#2e7d32")}})),
      barWidth:"70%", label:{show:true,position:"top",fontSize:10,color:ink2},
    }],
  });

  const tb=document.querySelector("#table-main tbody");
  R.forEach(function(r){
    tb.innerHTML+='<tr><th scope="row">'+r["轮次"]+'</th><td>'+r["开仓日"]+'</td><td>'+r["平仓日"]+'</td>'+
      '<td>'+fmt(r["ATM开仓"])+'</td><td>'+fmt(r["ATM-0.1开仓"])+'</td>'+
      '<td>'+fmt(r["ATM平仓"])+'</td><td>'+fmt(r["ATM-0.1平仓"])+'</td>'+
      '<td class="'+(r["盈利价差额"]>=0?"pos":"neg")+'">'+fmt(r["盈利价差额"])+'</td>'+
      '<td class="'+(r["单组盈亏元"]>=0?"pos":"neg")+'">'+r["单组盈亏元"].toLocaleString("zh-CN")+'</td>'+
      '<td>'+r["行权价"].toFixed(3)+" / "+r["低腿行权价"].toFixed(3)+'</td></tr>';
  });

  const E=DATA.extra;
  document.getElementById("guide").innerHTML =
    '<li><b>它把"一轮赚多少"拆成两个量：</b>开仓时收到的权利金（均值 '+fmt(E.credit_mean,4)+' 元/份）和平仓时付回去的成本（均值 '+fmt(E.cost_mean,4)+'）。'+
    '收多少由当时的 IV 决定、你控制不了；付多少取决于平仓时点、你可以控制。</li>'+
    '<li><b>定仓要用尾部，不是均值。</b>最差一轮 −'+fmt(Math.abs(S.min),4)+'（−'+Math.abs(E.max_loss_per).toFixed(0)+' 元/组，接近 0.1 元宽度的满仓亏损）；均值只有 '+fmt(S.mean,4)+
    '。按均值定仓会严重低估风险——这也是 50% 保证金下单轮最坏 −38% 的来源。</li>'+
    '<li><b>权利金高低不预测结果。</b>开仓权利金与盈利价差额的相关系数只有 '+E.corr.toFixed(2)+'；按权利金分三档，'+
    '低权利金组（'+fmt(E.tercile[0].credit,4)+'）胜率 '+pct(E.tercile[0].win)+'、高权利金组（'+fmt(E.tercile[2].credit,4)+'）胜率 '+pct(E.tercile[2].win)+'，并不单调。'+
    '所以"权利金 ≥ 宽度 30%"的过滤不是为了挑高权利金，而是为了避开费用占比过高的薄利月份。</li>'+
    '<li><b>留存率给出了平仓时点的依据。</b>盈利轮平均留住开仓权利金的 '+pct(E.capture_win,0)+'（中位 '+pct(E.capture_median,0)+'），亏损轮平均倒亏 '+pct(E.capture_loss,0)+'。'+
    '也就是说，到期前 6 天平仓时大部分时间价值已经落袋，剩下的部分要用最后一周的 gamma 风险去换——回测里"持有到期"确实比"到期前 6 天平仓"差。</li>'+
    '<li><b>亏损轮是"一次性打满"，不是"慢慢亏"。</b>19 个亏损轮的平仓价差在 0.086~0.0996 元之间，几乎顶到 0.1 元的宽度上限。'+
    '这说明亏损轮基本没有"中途止损"的余地——认赔时已经是最大亏损，所以止损应该用"标的价格距离"（close−low &gt; 0.10 元）而不是"权利金亏了百分之多少"。</li>'+
    '<li><b>手续费占比：</b>每轮 4 笔 × 2.5 元 = '+E.fee_per.toFixed(0)+' 元/组，对比中位数 '+fmt(S.median*10000,0)+' 元的毛收入约占 '+pct(E.fee_per/(S.median*10000),1)+
    '；若权利金跌到 0.02（200 元/组）以下，费用占比会超过 5%，这就是需要"权利金过滤"的现实原因。</li>';

  window.addEventListener("resize", function(){ line.resize(); hist.resize(); });
}
render();
</script>
</body>
</html>
"""


def main():
    d = json.load(open(os.path.join(OUT, "profit_gap.json"), encoding="utf-8"))
    js = open(ECHARTS, encoding="utf-8").read()
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(d, ensure_ascii=False))
    html = html.replace("<script>__ECHARTS__</script>", "<script>" + js + "</script>")
    path = os.path.join(OUT, "profit_gap.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
