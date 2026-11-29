# -*- coding: utf-8 -*-
"""PB 绝对阈值闸门 vs 分位闸门：报告."""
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
<title>闸门改成 PB<1.2：回测与结论</title>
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
  .banner{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--up);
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
  <h1>闸门改成「PB 绝对值 &lt; 1.2」</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、结果<span class="hint">30 万本金，50% 保证金，2.5 元/张/边</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">只改闸门规则，其余（到期日开仓、到期前 6 日平仓、权利金 ≥ 30%）不变</caption>
    <thead><tr><th scope="col">闸门</th><th scope="col">轮数</th><th scope="col">首单</th><th scope="col">末单</th>
      <th scope="col">期末资金</th><th scope="col">年化</th><th scope="col">最大回撤%</th>
      <th scope="col">年化/回撤</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>分位 &lt; 60%（现有计划）</span>
                      <span><i style="background:#b91c1c"></i>PB &lt; 1.2</span>
                      <span><i style="background:#b45309"></i>PB &lt; 1.3（最接近的固定阈值）</span></div>
  <svg id="chart" role="img" aria-label="不同闸门的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、为什么固定阈值不好用<span class="hint">上证50 的 PB 水平本身在漂移</span></h2>
<figure>
  <svg id="chart-pb" role="img" aria-label="PB 历史与 1.2 阈值" viewBox="0 0 960 300"></svg>
  <figcaption id="cap-pb"></figcaption>
</figure>

<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-year">
    <caption id="t2">每年的 PB 均值、两种闸门放行的轮数</caption>
    <thead><tr><th scope="col">年份</th><th scope="col">PB 年均</th><th scope="col">分位闸门轮数</th>
      <th scope="col">PB&lt;1.2 轮数</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论</h2>
<div class="note">
  <ol id="notes"></ol>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB（月频）· 脚本 scripts/pb_abs_gate.py ·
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
function pbChart(svg, data){
  const W=960,H=300,m={l:56,r:20,t:18,b:34};
  svg.innerHTML="";
  const vals=data.map(p=>p[1]);
  const lo=1.0, hi=Math.max.apply(null,vals)*1.05;
  const t0=ord(data[0][0]), t1=ord(data[data.length-1][0]);
  const y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  const x=d=>m.l+(ord(d)-t0)/(t1-t0)*(W-m.l-m.r);
  // 1.2 阈值线
  el("line",{x1:m.l,x2:W-m.r,y1:y(1.2),y2:y(1.2),stroke:"var(--up)","stroke-width":1.2,
    "stroke-dasharray":"5 4"},svg);
  const tl=el("text",{x:m.l+6,y:y(1.2)-6,"font-size":11,fill:"var(--up)"},svg);
  tl.textContent="PB = 1.2";
  [1.0,1.2,1.4,1.6,1.8,2.0].filter(v=>v<=hi).forEach(function(v){
    const tx=el("text",{x:m.l-8,y:y(v)+4,"text-anchor":"end","font-size":11,
      fill:"currentColor","fill-opacity":0.55},svg);
    tx.textContent=v.toFixed(1);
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
  const dpath=data.map((p,j)=>(j?"L":"M")+x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
  el("path",{d:dpath,fill:"none",stroke:"var(--pb)","stroke-width":1.6,"stroke-linejoin":"round"},svg);
}
function render(){
  const R=DATA.results;
  document.getElementById("sub").textContent =
    "现有 plan_pb60 的闸门是「PB 近 5 年分位 < 60%」；这里改成「PB 绝对值 < 1.2」，其他一律不动";

  document.getElementById("banner").innerHTML =
    "<b>结论：固定阈值明显更差。</b>PB<1.2 只有 "+R["PB<1.2"].rounds+" 轮，期末 "+fmt(R["PB<1.2"].final)+
    " 元（基准 "+fmt(R["分位<60%（基准）"].final)+"），年化 "+pct(R["PB<1.2"].cagr)+" vs "+pct(R["分位<60%（基准）"].cagr)+
    "。原因是上证50 的 PB 水平本身在漂移：2015 年 PB 1.5~2.0（1.2 不可达），2024 年只有 1.14（1.2 形同虚设）。";

  const tb=document.querySelector("#table-main tbody");
  ["分位<60%（基准）","PB<1.1","PB<1.2","PB<1.3","PB<1.4"].forEach(function(k){
    const v=R[k];
    const tr=document.createElement("tr");
    if(k==="PB<1.2") tr.className="key";
    tr.innerHTML='<th scope="row">'+k+'</th><td>'+v.rounds+'</td><td>'+(v.first||"–")+'</td><td>'+(v.last||"–")+'</td>'+
      '<td>'+fmt(v.final)+'</td><td>'+pct(v.cagr)+'</td><td>'+pct(v.ddp)+'</td>'+
      '<td>'+(v.cagr/v.ddp).toFixed(2)+'</td>';
    tb.appendChild(tr);
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_base},
    {color:"#b91c1c", points:DATA.eq_12},
    {color:"#b45309", points:DATA.eq_13},
  ]);
  document.getElementById("cap").textContent =
    "红线（PB<1.2）在 2015-2018 年几乎不动——那几年 PB 一直高于 1.2；橙线（PB<1.3）才追上了灰线的节奏。";

  pbChart(document.getElementById("chart-pb"), DATA.pb_curve);
  document.getElementById("cap-pb").textContent =
    "上证50 的 PB 从 2015 年的 1.5~2.0 一路下移到 2024 年的 1.1 附近，再回到 1.26。同一个 1.2，在不同年份含义完全不同。";

  const yb=document.querySelector("#table-year tbody");
  DATA.yearly.forEach(function(r){
    yb.innerHTML+='<tr><th scope="row">'+r.year+'</th><td>'+(r.pb?r.pb.toFixed(2):"–")+'</td>'+
      '<td>'+r.base+'</td><td>'+r.alt+'</td></tr>';
  });

  document.getElementById("notes").innerHTML =
    '<li><b>数字对比：</b>分位闸门 70 轮、期末 '+fmt(R["分位<60%（基准）"].final)+' 元、年化 '+pct(R["分位<60%（基准）"].cagr)+
    '、回撤 '+pct(R["分位<60%（基准）"].ddp)+'；PB<1.2 只有 '+R["PB<1.2"].rounds+' 轮、期末 '+fmt(R["PB<1.2"].final)+
    ' 元、年化 '+pct(R["PB<1.2"].cagr)+'、回撤 '+pct(R["PB<1.2"].ddp)+'。</li>'+
    '<li><b>根因是 PB 中枢在漂移。</b>2015 年均值 1.53、2017 年 1.29、2021 年 1.42，1.2 这条线在这些年份根本碰不到；2024 年均值只有 1.14，1.2 又几乎月月满足。固定阈值等于"用 2015 年的尺子量 2026 年的估值"。</li>'+
    '<li><b>放宽到 PB<1.3 就能贴近基准</b>（'+R["PB<1.3"].rounds+' 轮、年化 '+pct(R["PB<1.3"].cagr)+'），但这是事后挑出来的数字；PB<1.4 反而更差（年化 '+pct(R["PB<1.4"].cagr)+'、回撤 '+pct(R["PB<1.4"].ddp)+'）。收益对阈值极度敏感，说明这个参数不稳。</li>'+
    '<li><b>分位闸门的好处：自适应。</b>它永远相对于最近 5 年，估值中枢上移或下移都能自动换算，不需要每隔几年重设一次数字。</li>'+
    '<li><b>如果一定要用绝对阈值，</b>建议做成"滚动 5 年 PB 中位数 × 系数"（比如低于中位数的 0.95 倍），本质还是分位数，但更好理解。</li>';
}
render();
</script>
</body>
</html>
"""


def main():
    res = json.load(open(os.path.join(OUT, "pb_abs_gate.json"), encoding="utf-8"))
    eqs = json.load(open(os.path.join(OUT, "pb_abs_gate_eq.json"), encoding="utf-8"))
    con = sqlite3.connect(os.path.join(ROOT, "510050_options.sqlite"))
    pb = [(r[0], r[1]) for r in
          con.execute("SELECT trade_date, pb FROM index_valuation ORDER BY trade_date")]
    con.close()
    by_year = {}
    for d, v in pb:
        if d >= "2015":
            by_year.setdefault(d[:4], []).append(v)

    def years(rs):
        c = {}
        for r in rs:
            c[r["entry_date"][:4]] = c.get(r["entry_date"][:4], 0) + 1
        return c
    yb = years(res["分位<60%（基准）"]["detail"])
    ya = years(res["PB<1.2"]["detail"])
    yearly = []
    for y in sorted(yb.keys() | ya.keys()):
        vs = by_year.get(y, [])
        yearly.append({"year": y, "pb": sum(vs) / len(vs) if vs else None,
                       "base": yb.get(y, 0), "alt": ya.get(y, 0)})

    payload = {
        "results": {k: {kk: vv for kk, vv in v.items() if kk != "detail"} for k, v in res.items()},
        "eq_base": eqs["分位<60%（基准）"], "eq_12": eqs["PB<1.2"], "eq_13": eqs["PB<1.3"],
        "pb_curve": [[d, v] for d, v in pb if d >= "2015-01-01"],
        "yearly": yearly,
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "pb_abs_gate.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
