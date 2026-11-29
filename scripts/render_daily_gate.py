# -*- coding: utf-8 -*-
"""Render the daily-probe gate study."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>空仓期逐日探测 PB 分位：回测与结论</title>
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
  <h1>空仓期逐日探测 PB 分位 · 回测与结论</h1>
  <p class="sub" id="sub"></p>
</header>

<div class="banner" id="banner"></div>

<h2>一、三个版本<span class="hint">30 万本金，50% 保证金，无组数上限</span></h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t1" tabindex="0">
  <table id="table-main">
    <caption id="t1">只在"闸门挡住之后怎么办"上做区分</caption>
    <thead><tr><th scope="col">版本</th><th scope="col">轮数</th><th scope="col">期末资金</th>
      <th scope="col">年化</th><th scope="col">最大回撤%</th><th scope="col">最大回撤(元)</th>
      <th scope="col">年化/回撤</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>二、资金曲线</h2>
<figure>
  <div class="legend"><span><i style="background:#64748b"></i>只在到期日判断（现有计划）</span>
                      <span><i style="background:#b45309"></i>空仓期逐日探测</span>
                      <span><i style="background:#b91c1c"></i>平仓即探测（连续持仓）</span></div>
  <svg id="chart" role="img" aria-label="三种闸门规则的资金曲线" viewBox="0 0 960 400"></svg>
  <figcaption id="cap"></figcaption>
</figure>

<h2>三、逐日探测比基准多做的 6 轮</h2>
<div class="table-wrapper no-cap" role="region" aria-labelledby="t2" tabindex="0">
  <table id="table-extra">
    <caption id="t2">这些是原本要空仓、但分位在月中回落而提前开的仓</caption>
    <thead><tr><th scope="col">开仓日</th><th scope="col">平仓日</th><th scope="col">行权价</th>
      <th scope="col">组数</th><th scope="col">单组盈亏</th><th scope="col">盈亏</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<h2>四、结论</h2>
<div class="note">
  <ol>
    <li><b>逐日探测只带来 4.8% 的期末差异，来源是一轮运气。</b>多做的 6 轮里 4 轮亏损（2018-03、2022-08、2023-09 合计 −46 万），靠 2026-02-02 那一轮 +90 万才把总账翻正。把这一轮拿掉，多做的部分是净亏 20 万。</li>
    <li><b>回撤反而变大。</b>年化 34.6% → 35.1%（+0.5pp），最大回撤 42.9% → 47.1%（+4.2pp），年化/回撤从 0.81 降到 0.75。本质上是用更大的风险换了一点点收益，性价比是负的。</li>
    <li><b>"平仓即探测"（连续持仓）明显更差。</b>多做的 48 轮合计 −218 万（28 胜 +1,045 万、20 负 −1,263 万），年化掉到 32.2%、回撤升到 56.2%。现有计划在平仓后等 6 天再开仓，这个"空窗"其实是免费的减震器。</li>
    <li><b>为什么直觉不成立。</b>PB 分位在月中回落，往往是因为标的价格在跌——这时候提前开仓，等于在下跌中途接货。等下一个到期日，相当于强制自己"隔夜再看一眼"，反而过滤掉了一部分下跌中的冲动。</li>
    <li><b>如果一定要改，改这个方向：</b>在到期日判断之外，允许"分位显著低于 40%（而不是 60%）时提前开仓"——把提前开仓的门槛压低，只在极端便宜时抢跑。</li>
  </ol>
</div>

<h2>五、口径说明</h2>
<div class="note">
  <ul>
    <li><b>日频 PB</b>：库里的 PB 是月频，这里用「月末 PB × (ETF 当日价 ÷ ETF 月末价)」估算每天的分位（假设净资产在一个月内不变，误差很小）。</li>
    <li><b>分位</b>：把当日 PB 放到最近 60 个月末 PB 里排名，得到 0~100% 的分位。</li>
    <li><b>入场合约</b>：触发当天选最近的、且到期前 6 个交易日仍晚于当天的合约月；平仓仍为到期前第 6 个交易日。</li>
    <li><b>费用</b>：2.5 元/张/边；保证金 1,000 元/组；仓位 = ⌊50% × 资金 ÷ 1,000⌋，无上限。</li>
  </ul>
</div>

<footer>
  数据源：510050_options.sqlite + 乐咕乐股 PB · 脚本 scripts/daily_gate2.py ·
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
  const V=DATA.summary;
  document.getElementById("sub").textContent =
    "规则改为：闸门关闭时不等下一个到期日，每天看一次 PB 分位，低于 60% 就立刻开仓；30 万本金，50% 保证金，无组数上限";

  document.getElementById("banner").innerHTML =
    "<b>结论：不推荐。</b>逐日探测把年化从 34.6% 提到 35.1%（+0.5pp），但最大回撤从 42.9% 涨到 47.1%，"+
    "而且这 +4.8% 的期末差异几乎全部来自 2026-02-02 那一轮（+90 万）；其余 5 轮合计净亏 20 万。"+
    "如果改成「平仓即探测」的连续持仓，反而明显变差（年化 32.2%、回撤 56.2%）。";

  const labels={"monthly":"只在到期日判断（现有计划）","mid":"空仓期逐日探测","daily":"平仓即探测（连续持仓）"};
  const tb=document.querySelector("#table-main tbody");
  ["monthly","mid","daily"].forEach(function(k){
    const v=V[k];
    const tr=document.createElement("tr");
    if(k==="mid") tr.className="key";
    tr.innerHTML='<th scope="row">'+labels[k]+'</th><td>'+v.rounds+'</td><td>'+fmt(v.final)+'</td>'+
      '<td>'+pct(v.cagr)+'</td><td>'+pct(v.ddp)+'</td><td>'+fmt(v.dd)+'</td>'+
      '<td>'+(v.cagr/v.ddp).toFixed(2)+'</td>';
    tb.appendChild(tr);
  });

  const eb=document.querySelector("#table-extra tbody");
  DATA.extra.forEach(function(r){
    eb.innerHTML+='<tr><th scope="row">'+r.entry+'</th><td>'+r.exit+'</td>'+
      '<td>'+r.K1.toFixed(3)+" / "+r.K2.toFixed(3)+'</td><td>'+r.lots+'</td>'+
      '<td class="'+(r.pnl_per>=0?"pos":"neg")+'">'+fmt(r.pnl_per)+'</td>'+
      '<td class="'+(r.pnl>=0?"pos":"neg")+'">'+fmt(r.pnl)+'</td></tr>';
  });

  chart(document.getElementById("chart"), [
    {color:"#64748b", points:DATA.eq_monthly},
    {color:"#b45309", points:DATA.eq_mid},
    {color:"#b91c1c", points:DATA.eq_daily},
  ]);
  document.getElementById("cap").textContent =
    "红线的波动明显更大：连续持仓在 2024-2026 年的几次下跌里回撤更深；橙线与灰线大部分重合，只在少数时段分开。";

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
    s = json.load(open(os.path.join(OUT, "daily_gate.json"), encoding="utf-8"))
    eq = json.load(open(os.path.join(OUT, "daily_gate_eq.json"), encoding="utf-8"))
    m = {r["entry"] for r in s["monthly"]["detail"]}
    extra = [r for r in s["mid"]["detail"] if r["entry"] not in m]
    payload = {
        "summary": {k: {kk: vv for kk, vv in v.items() if kk != "detail"} for k, v in s.items()},
        "extra": extra,
        "eq_monthly": eq["monthly"], "eq_mid": eq["mid"], "eq_daily": eq["daily"],
    }
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    path = os.path.join(OUT, "daily_gate_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
