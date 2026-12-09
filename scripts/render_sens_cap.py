# -*- coding: utf-8 -*-
"""Render 参数敏感性报告 (364 组, 含 3D 曲面)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
ASSETS = os.path.join(ROOT, "assets")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>参数敏感性检验 · 364 组（上限 5,000 组）</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 72px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1200px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(22px,3.2vw,32px);margin:0 0 6px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);
    border-radius:var(--radius);padding:15px 18px;margin-top:18px}
  .chart{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:8px}
  .table-wrapper{overflow:auto;max-inline-size:100%;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  .no-cap{max-block-size:none}
  .scroll{max-block-size:620px}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500;position:sticky;left:0;background:var(--panel)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  tbody tr.best td,tbody tr.best th{background:color-mix(in srgb, #2e7d32 10%, var(--panel));font-weight:650}
  tbody tr.worst td,tbody tr.worst th{background:color-mix(in srgb, #c62828 8%, var(--panel))}
  .pos{color:var(--up)} .neg{color:var(--down)}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px}
  .note h3{font-size:15px;margin:16px 0 6px}
  .note h3:first-child{margin-top:0}
  .note ol,.note ul{margin:6px 0 0;padding-left:20px}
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
  footer{margin-top:38px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>参数敏感性检验 · 364 组（开仓上限 5,000 组）</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、参数立方体<span class="hint">x = PB 分位 ｜ y = 权利金 ｜ z = 保证金 ｜ 颜色 = 期末资金</span></h2>
<div class="chart"><div id="cube" style="height:560px"></div></div>

<h2>二、杠杆关系<span class="hint">按权利金分组，PB 维取中位数——四条线几乎平行，说明保证金是纯缩放</span></h2>
<div class="chart"><div id="lev" style="height:420px"></div></div>

<h2>三、5,000 组上限的影响<span class="hint">同样 364 组，加不加上限的对比</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="tc" tabindex="0">
  <table id="table-cap">
    <caption id="tc">上限只在"资金增长 + 高仓位"时才生效：50% 以下完全不受影响，80% 档有 17/28 组被削</caption>
    <thead><tr><th scope="col">保证金</th><th scope="col">期末中位（无上限）</th><th scope="col">期末中位（5,000 组上限）</th>
      <th scope="col">变化</th><th scope="col">受影响的组合</th><th scope="col">最好一组（无→有）</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、沿三个维度的边际效应<span class="hint">其余两维全部平均</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-margin">
    <caption id="t1">保证金比例：唯一单调的维度——回撤随比例近乎线性上升，收益却在 65% 之后开始收敛</caption>
    <thead><tr><th scope="col">保证金</th><th scope="col">期末资金（中位）</th><th scope="col">年化（中位）</th>
      <th scope="col">最大回撤（中位）</th><th scope="col">年化/回撤</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-pb">
    <caption id="t2">PB 分位：中位数在 60% 见顶，65%~70% 掉一半，75% 又回来——<b>不单调，是噪声</b></caption>
    <thead><tr><th scope="col">PB 分位</th><th scope="col">期末中位</th><th scope="col">期末最小</th>
      <th scope="col">期末最大</th><th scope="col">轮数中位</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<div class="table-wrapper no-cap" role="region" aria-labelledby="t3" tabindex="0">
  <table id="table-cr">
    <caption id="t3">权利金宽度：30% 最好，40% 只剩 29 轮——<b>是"入场次数不够"的机械效应</b></caption>
    <thead><tr><th scope="col">权利金 ≥</th><th scope="col">期末中位</th><th scope="col">期末最小</th>
      <th scope="col">期末最大</th><th scope="col">轮数中位</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>五、固定 50% 仓位时 PB × 权利金 的网格<span class="hint">单位：万元</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t4" tabindex="0">
  <table id="table-grid">
    <caption id="t4">同一行内从左到右看权利金，同一列内从上往下看 PB——没有平滑的梯度</caption>
    <thead><tr><th scope="col">PB 分位</th><th scope="col">≥25%</th><th scope="col">≥30%</th>
      <th scope="col">≥35%</th><th scope="col">≥40%</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>六、全部 364 组结果<span class="hint">按期末资金排序</span></h2>
<div class="table-wrapper scroll" role="region" aria-labelledby="t5" tabindex="0">
  <table id="table-all">
    <caption id="t5">绿色 = 最好，红色 = 最差；注意最好一组是 80% 保证金、回撤 78.6%——已经贴着你的 80% 极限</caption>
    <thead><tr><th scope="col">排名</th><th scope="col">PB 分位</th><th scope="col">权利金</th>
      <th scope="col">保证金</th><th scope="col">期末资金</th><th scope="col">年化</th>
      <th scope="col">最大回撤%</th><th scope="col">轮数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>七、结论</h2>
<div class="note" id="notes"></div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/sens_run.py、render_sens.py ·
  图表：Apache ECharts + ECharts-GL（已内联，离线可用）· 本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>__ECHARTS__</script>
<script>__ECHARTS_GL__</script>
<script>
const DATA = __PAYLOAD__;
const W = v => (v/10000);
const fmt = (v,d=0)=> v==null?"–":v.toLocaleString("zh-CN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=1)=> v==null?"–":(v*100).toFixed(d)+"%";
function render(){
  const R=DATA.results, PB=DATA.pb, CR=DATA.cr, FR=DATA.fr;
  document.getElementById("sub").textContent =
    "连续持仓、无冷却；PB 50~80%（7）× 权利金 25~40%（4）× 保证金 20~80%（13）= 364 组；单轮最多 5,000 组；30 万本金、2.5 元/张/边";

  const best=DATA.best, worst=DATA.worst;
  document.getElementById("banner").innerHTML =
    "<b>加上 5,000 组上限后，结论没变：只有保证金是「规律」，PB 和权利金仍是「噪声」。</b>"+
    "上限削掉了高仓位组合的复利尾部——最好的一组从 6,383 万降到 "+fmt(best.final)+" 元（−58%），"+
    "因为它 2020-01 就打满 5,000 组，之后只能线性增长。50% 及以下仓位完全不受影响（资金没到 1,000 万）。"+
    "PB 分位和权利金宽度的锯齿形状与无上限版完全一致。";

  // --- 3D 曲面: x=保证金, y=PB, z=log10(倍数) ---
  const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const ink2 = isDark ? "#a8a79f" : "#5b5b57";
  const colors = ["#2563eb", "#0891b2", "#b45309", "#c62828"];
  function makeSurfaces(zKey, log){
    return CR.map(function(c, ci){
      const data = [];
      PB.forEach(function(p, yi){
        FR.forEach(function(f, xi){
          const r = R.find(x=>x.pb===p && x.cr===c && x.frac===f);
          if(!r) return;
          const z = log ? Math.log10(Math.max(1, r[zKey]/300000)) : r[zKey]*100;
          data.push([xi, yi, +z.toFixed(4)]);
        });
      });
      return {
        type:"surface", name:"权利金≥"+c+"%",
        data: data, shading:"lambert", wireframe:{show:false},
        itemStyle:{color:colors[ci], opacity: 0.62},
        emphasis:{itemStyle:{opacity:0.9}},
      };
    });
  }
  const axisCommon = {
    type:"value", nameTextStyle:{color:ink2},
    axisLabel:{color:ink2, fontSize:11},
    axisLine:{lineStyle:{color:ink2}},
    splitLine:{show:true, lineStyle:{color:isDark?"#33322e":"#e6e5e0"}},
  };
  const xA = function(){ return Object.assign({}, axisCommon, {min:0, max:FR.length-1, interval:1,
      name:"保证金", axisLabel:{color:ink2,fontSize:10,formatter:v=>FR[Math.round(v)]+"%"} }); };
  const yA = function(){ return Object.assign({}, axisCommon, {min:0, max:PB.length-1, interval:1,
      name:"PB分位", axisLabel:{color:ink2,fontSize:10,formatter:v=>"<"+PB[Math.round(v)]+"%"} }); };
  // --- 参数立方体: xyz = 三个参数, 颜色 = 期末资金 ---
  const cubeData = R.map(function(r){
    return [PB.indexOf(r.pb), CR.indexOf(r.cr), FR.indexOf(r.frac), Math.round(r.final)];
  });
  const cube = echarts.init(document.getElementById("cube"));
  cube.setOption({
    tooltip:{formatter:function(p){
      const d=p.data;
      return "PB&lt;"+PB[d[0]]+"%　权利金≥"+CR[d[1]]+"%　保证金 "+FR[d[2]]+"%<br/>期末："+
        fmt(d[3])+" 元";
    }},
    visualMap:{min:300000, max:6.4e7, dimension:3, calculable:true, precision:0,
      text:["高","低"], textStyle:{color:ink2},
      inRange:{color:["#1d4ed8","#0891b2","#22c55e","#f59e0b","#dc2626"]},
      left:10, bottom:10, itemWidth:12, itemHeight:120},
    xAxis3D:{type:"value", min:0, max:PB.length-1, interval:1, name:"PB分位",
      axisLabel:{color:ink2,fontSize:10,formatter:v=>"<"+PB[Math.round(v)]+"%"},
      splitLine:{show:true,lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    yAxis3D:{type:"value", min:0, max:CR.length-1, interval:1, name:"权利金",
      axisLabel:{color:ink2,fontSize:10,formatter:v=>">="+CR[Math.round(v)]+"%"},
      splitLine:{show:true,lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    zAxis3D:{type:"value", min:0, max:FR.length-1, interval:2, name:"保证金",
      axisLabel:{color:ink2,fontSize:10,formatter:v=>FR[Math.round(v)]+"%"},
      splitLine:{show:true,lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    grid3D:{boxWidth:110,boxDepth:60,boxHeight:90,viewControl:{distance:210,alpha:20,beta:35}},
    series:[{type:"scatter3D", data:cubeData, symbolSize:5, shading:"lambert",
      itemStyle:{opacity:0.9}, emphasis:{itemStyle:{opacity:1}}}],
  });

  // --- 杠杆关系折线: 按权利金分组, PB 取中位 ---
  const lev = echarts.init(document.getElementById("lev"));
  lev.setOption({
    tooltip:{trigger:"axis"},
    legend:{data:CR.map(c=>"权利金≥"+c+"%"), textStyle:{color:ink2}, top:0},
    grid:{left:76,right:30,top:44,bottom:62},
    xAxis:{type:"category", data:FR.map(f=>f+"%"), name:"保证金", nameLocation:"middle", nameGap:30,
      nameTextStyle:{color:ink2}, axisLabel:{color:ink2,fontSize:11}, axisLine:{lineStyle:{color:ink2}}},
    yAxis:{type:"value", name:"期末资金（中位）", nameTextStyle:{color:ink2},
      axisLabel:{color:ink2,fontSize:11,formatter:v=>fmt(v/10000)+"万"},
      splitLine:{lineStyle:{color:isDark?"#33322e":"#e6e5e0"}}},
    series: CR.map(function(c, ci){
      return {name:"权利金≥"+c+"%", type:"line", smooth:true, symbolSize:5,
        lineStyle:{color:colors[ci], width:2}, itemStyle:{color:colors[ci]},
        data: FR.map(function(f){
          const v = R.filter(x=>x.pb>0 && x.cr===c && x.frac===f).map(x=>x.final).sort((a,b)=>a-b);
          return v[Math.floor(v.length/2)];
        })};
    }),
  });

  // 边际表
  const mb=document.querySelector("#table-margin tbody");
  DATA.margins.forEach(function(m){
    mb.innerHTML+='<tr><th scope="row">'+m.frac+'%</th><td>'+fmt(m.median)+'</td><td>'+pct(m.cagr)+'</td>'+
      '<td>'+pct(m.ddp)+'</td><td>'+(m.cagr/m.ddp).toFixed(2)+'</td></tr>';
  });
  const cb2=document.querySelector("#table-cap tbody");
  DATA.cap_cmp.forEach(function(m){
    const chg = m.cons/m.uncons - 1;
    cb2.innerHTML+='<tr><th scope="row">'+m.frac+'%</th><td>'+fmt(m.uncons)+'</td><td>'+fmt(m.cons)+'</td>'+
      '<td class="'+(chg<-0.005?"neg":"")+'">'+(chg*100).toFixed(1)+'%</td><td>'+m.affected+' / 28</td>'+
      '<td>'+fmt(m.best_u/10000)+'万 → '+fmt(m.best_c/10000)+'万</td></tr>';
  });

  const pb=document.querySelector("#table-pb tbody");
  DATA.pb_margins.forEach(function(m){
    pb.innerHTML+='<tr><th scope="row">'+m.key+'</th><td>'+fmt(m.median)+'</td><td>'+fmt(m.min)+'</td>'+
      '<td>'+fmt(m.max)+'</td><td>'+m.rounds+'</td></tr>';
  });
  const cb=document.querySelector("#table-cr tbody");
  DATA.cr_margins.forEach(function(m){
    cb.innerHTML+='<tr><th scope="row">≥'+m.key+'%</th><td>'+fmt(m.median)+'</td><td>'+fmt(m.min)+'</td>'+
      '<td>'+fmt(m.max)+'</td><td>'+m.rounds+'</td></tr>';
  });

  const gb=document.querySelector("#table-grid tbody");
  DATA.grid.forEach(function(row){
    gb.innerHTML+='<tr><th scope="row">PB&lt;'+row.pb+'%</th>'+
      row.v.map(v=>'<td>'+fmt(v/10000,0)+'</td>').join("")+'</tr>';
  });

  const ab=document.querySelector("#table-all tbody");
  const sorted=R.slice().sort((a,b)=>b.final-a.final);
  sorted.forEach(function(r,i){
    const cls = i===0 ? "best" : (i===R.length-1 ? "worst" : "");
    ab.innerHTML+='<tr class="'+cls+'"><td>'+(i+1)+'</td><td>PB&lt;'+r.pb+'%</td><td>≥'+r.cr+'%</td>'+
      '<td>'+r.frac+'%</td><td>'+fmt(r.final)+'</td><td>'+pct(r.cagr)+'</td><td>'+pct(r.ddp)+'</td>'+
      '<td>'+r.rounds+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<h3>一、三个维度，两种性质</h3>'+
    '<p><b>保证金比例 = 杠杆，是确定性的。</b>中位回撤 20% 档 25.4% → 50% 档 56.6% → 80% 档 79.5%，几乎线性；'+
    '收益则在 65% 之后收敛（65%→80%，资金中位从 678 万只升到 722 万）。<b>加杠杆到一定程度，只增加风险不增加效率。</b></p>'+
    '<p><b>PB 分位和权利金宽度 = 噪声。</b>PB 从 60% 挪到 65%，中位资金从 636 万掉到 329 万（腰斩），挪到 75% 又回到 394 万；'+
    '同一列里（固定 PB、固定仓位）权利金 30%→35% 的中位数是 837→478 万。这种锯齿状没有经济含义，只是哪几轮被放进来的差别。</p>'+
    '<h3>二、为什么 40% 权利金会崩</h3>'+
    '<p>不是"质量变差"，而是<b>入场次数不够</b>：权利金 ≥40% 在 11 年里只剩中位 29 轮（30% 档是 92 轮），'+
    '资金没有足够的复利次数。这也说明——过滤条件不能只看"每笔期望"，还要看"机会密度"。</p>'+
    '<h3>三、5,000 组上限做了什么</h3>'+
    '<p><b>双向截断。</b>上限同时封住了"最赚"和"最亏"的两端：80% 档最好的一组从 6,383 万掉到 2,694 万（−58%），'+
    '但 28 组的中位数反而从 7,215 万升到 8,519 万——因为亏得最惨的那几组也被封住了。'+
    '结果是<b>离散度变小、分布变"扁"</b>：最好的少赚，最差的不至于归零。</p>'+
    '<p>具体影响范围：50% 及以下完全不受影响（资金到 2026 年也没到 1,000 万）；'+
    '60% 档 11/28 组被削、65% 档 12/28、80% 档 17/28。最好的一组在 <b>2020-01-14 第 43 轮</b>就打满 5,000 组，之后只能线性增长。</p>'+
    '<p>对参数选择的影响：<b>高仓位（70%~80%）的吸引力被削弱了。</b>无上限时 80% 档最好能到 6,383 万，有上限只有 2,694 万，'+
    '和 60% 档的 2,069 万差距缩小到 30%——多冒 20pp 回撤换 30% 收益，不划算。</p>'+
    '<h3>四、最好的一组能信吗</h3>'+
    '<p>最好 = PB&lt;60%、权利金≥30%、保证金 80%，期末 6,383 万、回撤 78.6%。<b>不能信</b>：'+
    '（1）它正好在 60% 这个"尖峰"上，左右一格就掉一半；（2）78.6% 的回撤已经贴着 80% 的上限；'+
    '（3）80% 保证金在实盘意味着单轮最坏亏掉近 100% 资金；'+
    '（4）加上 5,000 组上限后它只剩 2,694 万，和 60% 档的 2,069 万差距很小。这是典型的「最优参数 = 最幸运的样本」。</p>'+
    '<h3>五、可以依赖的三个结论</h3>'+
    '<ol>'+
    '<li><b>杠杆用风险预算定，不用回测定</b>：想要 50% 回撤 → 选 40%~45% 保证金；想要 60% → 选 55%~60%；'+
    '不要盯着"哪个组合收益最高"。</li>'+
    '<li><b>PB 60% 是一个合理的中心值，但别把 55/65 当作"更差/更好"的精细刻度</b>——在噪声范围内它们是一回事。'+
    '55~65 都在可接受区间，选 60 只是因为它有经济含义（估值中枢附近以下才卖）。</li>'+
    '<li><b>权利金 25~35% 都行，40% 太紧</b>：过滤的意义是"避开薄利月份"，不是"越严越好"——太严就没有交易了。</li>'+
    '</ol>'+
    '<h3>六、这套检验暴露了什么</h3>'+
    '<p>整个策略的收益对参数是"尖峰状"的，意味着<b>它的历史表现里有很大比例是路径运气</b>。'+
    '真正稳健的部分只有两块：估值闸门的方向（便宜时卖、贵时不卖）和杠杆的风控作用。'+
    '其余"调参能多赚 2 倍"的说法，都经不起挪一格的检验。</p>';
}
render();
</script>
</body>
</html>
"""


def main():
    import statistics as st
    rs = json.load(open(os.path.join(OUT, "sens_cap_results.json"), encoding="utf-8"))
    PB = [50, 55, 60, 65, 70, 75, 80]
    CR = [25, 30, 35, 40]
    FR = [20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80]
    best = max(rs, key=lambda r: r["final"])
    worst = min(rs, key=lambda r: r["final"])

    margins = []
    for f in FR:
        v = [r for r in rs if r["frac"] == f]
        margins.append({"frac": f, "median": st.median(x["final"] for x in v),
                        "cagr": st.median(x["cagr"] for x in v),
                        "ddp": st.median(x["ddp"] for x in v)})
    pb_m = []
    for p in PB:
        v = [r for r in rs if r["pb"] == p]
        pb_m.append({"key": str(p), "median": st.median(x["final"] for x in v),
                     "min": min(x["final"] for x in v), "max": max(x["final"] for x in v),
                     "rounds": st.median(x["rounds"] for x in v)})
    cr_m = []
    for c in CR:
        v = [r for r in rs if r["cr"] == c]
        cr_m.append({"key": str(c), "median": st.median(x["final"] for x in v),
                     "min": min(x["final"] for x in v), "max": max(x["final"] for x in v),
                     "rounds": st.median(x["rounds"] for x in v)})
    grid = []
    for p in PB:
        grid.append({"pb": p, "v": [next(r["final"] for r in rs if r["pb"] == p and r["cr"] == c and r["frac"] == 50)
                                    for c in CR]})
    raw = json.load(open(os.path.join(OUT, "sens_results.json"), encoding="utf-8"))
    A = {(r["pb"], r["cr"], r["frac"]): r for r in raw}
    cap_cmp = []
    for f in FR:
        sub_c = [r for r in rs if r["frac"] == f]
        sub_u = [r for r in raw if r["frac"] == f]
        cap_cmp.append({"frac": f,
                        "cons": st.median(x["final"] for x in sub_c),
                        "uncons": st.median(x["final"] for x in sub_u),
                        "affected": sum(1 for x in sub_c if abs(x["final"] - A[(x["pb"], x["cr"], x["frac"])]["final"]) > 1),
                        "best_c": max(x["final"] for x in sub_c),
                        "best_u": max(x["final"] for x in sub_u)})
    payload = {"results": rs, "best": best, "worst": worst, "pb": PB, "cr": CR, "fr": FR,
               "margins": margins, "pb_margins": pb_m, "cr_margins": cr_m, "grid": grid,
               "cap_cmp": cap_cmp}
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    html = html.replace("<script>__ECHARTS__</script>",
                        "<script>" + open(os.path.join(ASSETS, "echarts.min.js"), encoding="utf-8").read() + "</script>")
    html = html.replace("<script>__ECHARTS_GL__</script>",
                        "<script>" + open(os.path.join(ASSETS, "echarts-gl.min.js"), encoding="utf-8").read() + "</script>")
    path = os.path.join(OUT, "sens_cap_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, "%.2f MB" % (len(html) / 1024 / 1024))


if __name__ == "__main__":
    main()
