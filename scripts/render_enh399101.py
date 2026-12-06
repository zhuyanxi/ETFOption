# -*- coding: utf-8 -*-
"""Render 399101 中小综指增强策略研究报告 (单文件 HTML)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>399101 中小综指增强策略研究</title>
<style>
  :root{--bg:#f6f6f4;--panel:#fff;--ink:#1c1c1a;--ink-2:#5b5b57;--line:#e2e1dc;
        --up:#c62828;--down:#2e7d32;--acc:#b45309;--blue:#1d4ed8;--radius:10px}
  @media (prefers-color-scheme: dark){
    :root{--bg:#141413;--panel:#1d1d1b;--ink:#f0efea;--ink-2:#a8a79f;--line:#33322e;
          --up:#ff6b6b;--down:#4ade80;--acc:#f0a868;--blue:#7aa2ff}}
  *{box-sizing:border-box}
  body{margin:0;padding:0 20px 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto}
  header{padding:40px 0 6px}
  h1{font-size:clamp(21px,3vw,30px);margin:0 0 6px}
  .sub{color:var(--ink-2);margin:0}
  h2{font-size:17px;margin:34px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  h3{font-size:14.5px;margin:20px 0 10px;font-weight:600}
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:3px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  figure{margin:0 0 14px;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .table-wrapper{overflow:auto;max-inline-size:100%;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);margin-bottom:14px}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;top:0;z-index:1;background:var(--panel);text-align:right;font-weight:600;
    color:var(--ink-2);font-size:12px;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line)}
  thead th:first-child{text-align:left}
  tbody td,tbody th{padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums;text-align:right}
  tbody th{text-align:left;font-weight:500}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  tbody tr.key td,tbody tr.key th{background:color-mix(in srgb, var(--acc) 8%, var(--panel));font-weight:600}
  tbody tr:hover td,tbody tr:hover th{background:color-mix(in srgb, var(--ink) 4%, var(--panel))}
  .legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--ink-2);padding:2px 4px 8px}
  .legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:5px;vertical-align:middle}
  .legend i.sq{height:9px;border-radius:2px}
  .note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px}
  .note ol{margin:8px 0 0;padding-left:20px}
  .note li{margin:7px 0}
  .tags{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 0}
  .tag{font-size:12px;color:var(--ink-2);border:1px solid var(--line);border-radius:999px;padding:2px 10px;background:var(--panel)}
  footer{margin-top:36px;padding-top:14px;border-top:1px solid var(--line);color:var(--ink-2);font-size:12.5px}
  @container (width < 620px){
    table,thead,tbody,tr,th,td{display:block}
    thead{display:none}
    tbody tr{padding:8px 12px 10px;border-bottom:1px solid var(--line)}
    tbody td,tbody th{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;
      white-space:normal;text-align:right;background:none;position:static}
  }
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>399101 中小综指增强策略研究</h1>
  <p class="sub" id="sub"></p>
  <div class="tags" id="tags"></div>
</header>

<ul class="kpis" id="kpis"></ul>

<h2>一、因子有效性检验<span class="hint">月度调仓 · 2009-01 ~ 2026-10 · 横截面 Spearman IC</span></h2>
<div class="table-wrapper" role="region" aria-label="单因子 IC 表">
  <table id="t-ic">
    <caption>表 1　单因子 Rank IC（按调仓周期末因子值 vs 下一期收益，Top 为因子值最高组）</caption>
    <thead><tr><th scope="col">因子</th><th scope="col">IC 均值</th><th scope="col">IC IR</th>
      <th scope="col">t 值</th><th scope="col">IC&gt;0 占比</th><th scope="col">期数</th>
      <th scope="col">周频 IC</th><th scope="col">周频 IC IR</th></tr></thead>
    <tbody></tbody>
  </table>
</div>

<figure>
  <svg id="chart-q" viewBox="0 0 960 380" role="img" aria-label="因子分层月均收益"></svg>
  <figcaption>图 1　关键因子的五分组月均收益（Q1=因子值最低，Q5=最高；市值因子 Q5=最小市值）。
  小市值、BP、SP 的单调性最好，质量类因子（ROE/毛利率）几乎没有区分度。</figcaption>
</figure>

<h2>二、策略净值<span class="hint">信号=周期末收盘，执行=次日开盘；单边成本 0.15%（含佣金/印花/冲击）</span></h2>
<figure>
  <svg id="chart-nav" viewBox="0 0 960 430" role="img" aria-label="策略净值曲线"></svg>
  <figcaption>图 2　主策略（月度/周度调仓）与基准净值（对数坐标）。等权基准=全部可交易成分股等权，用同一套执行模型与成本。</figcaption>
</figure>
<div class="legend" id="legend-nav"></div>
<figure>
  <svg id="chart-dd" viewBox="0 0 960 210" role="img" aria-label="主策略回撤"></svg>
  <figcaption>图 3　主策略（月度调仓）回撤。</figcaption>
</figure>

<h2>三、年度与分区间表现</h2>
<figure>
  <svg id="chart-year" viewBox="0 0 960 360" role="img" aria-label="年度收益对比"></svg>
  <figcaption>图 4　主策略（月度）与 399101 指数年度收益对比。</figcaption>
</figure>
<div class="table-wrapper"><table id="t-year">
  <caption>表 2　年度收益与超额</caption>
  <thead><tr><th scope="col">年份</th><th scope="col">主策略(综合)</th><th scope="col">纯小市值</th><th scope="col">399101 指数</th><th scope="col">超额</th></tr></thead>
  <tbody></tbody></table></div>
<div class="table-wrapper"><table id="t-sub">
  <caption>表 3　分区间表现</caption>
  <thead><tr><th scope="col">区间</th><th scope="col">主策略年化</th><th scope="col">指数年化</th>
    <th scope="col">主策略超额</th><th scope="col">纯小市值年化</th><th scope="col">纯小市值超额</th>
    <th scope="col">波动率</th><th scope="col">最大回撤</th><th scope="col">IR</th></tr></thead><tbody></tbody></table></div>

<h2>四、稳健性检验</h2>
<div class="table-wrapper"><table id="t-grid">
  <caption>表 4　策略变体对比（Top50，成本 0.15%/边；年化换手为单边换手）</caption>
  <thead><tr><th scope="col">变体</th><th scope="col">调仓</th><th scope="col">年化收益</th>
    <th scope="col">年化超额</th><th scope="col">波动率</th><th scope="col">最大回撤</th>
    <th scope="col">IR</th><th scope="col">年化换手</th></tr></thead><tbody></tbody></table></div>
<div class="table-wrapper"><table id="t-topn">
  <caption>表 5　持仓数量敏感性（主策略）</caption>
  <thead><tr><th scope="col">变体</th><th scope="col">调仓</th><th scope="col">TopN</th>
    <th scope="col">年化收益</th><th scope="col">年化超额</th><th scope="col">最大回撤</th>
    <th scope="col">IR</th><th scope="col">年化换手</th></tr></thead><tbody></tbody></table></div>
<div class="table-wrapper"><table id="t-cost">
  <caption>表 6　交易成本敏感性（主策略 Top50）</caption>
  <thead><tr><th scope="col">调仓</th><th scope="col">单边成本</th><th scope="col">年化收益</th>
    <th scope="col">年化超额</th><th scope="col">最大回撤</th><th scope="col">IR</th></tr></thead><tbody></tbody></table></div>

<div class="table-wrapper"><table id="t-wsens">
  <caption>表 7　小市值权重敏感性（月度 Top50；其余权重在 7 个财务因子上按比例分配）</caption>
  <thead><tr><th scope="col">小市值权重</th><th scope="col">年化收益</th><th scope="col">年化超额</th>
    <th scope="col">波动率</th><th scope="col">最大回撤</th><th scope="col">IR</th>
    <th scope="col">年化换手</th></tr></thead><tbody></tbody></table></div>

<h2>五、最新一期持仓示例<span class="hint" id="latest-hint"></span></h2>
<div class="table-wrapper"><table id="t-latest">
  <caption>主策略（综合得分前 20，2026-11 调仓信号）</caption>
  <thead><tr><th scope="col">代码</th><th scope="col">名称</th><th scope="col">行业</th>
    <th scope="col">流通市值(亿)</th><th scope="col">BP</th><th scope="col">EP</th>
    <th scope="col">ROE(TTM)</th><th scope="col">净利增速</th><th scope="col">综合得分</th></tr></thead>
  <tbody></tbody></table></div>

<h2>六、结论与局限</h2>
<div class="note"><ol id="notes"></ol></div>

<footer>
  数据：399101 中小综指及 956 只成分股日K（2004-06 ~ 2026-12-01）、历史财报（1999 ~ 2026Q3，按公告日 PIT）、
  历史流通股本 · 本页为单文件离线报告，无外部依赖。
</footer>
</div>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const has = v => v !== null && v !== undefined && !Number.isNaN(v);
const fmt = (v, d = 2) => has(v) ? Number(v).toLocaleString("zh-CN", {minimumFractionDigits: d, maximumFractionDigits: d}) : "–";
const pct = (v, d = 1) => has(v) ? (v * 100).toFixed(d) + "%" : "–";
const spct = (v, d = 1) => has(v) ? (v >= 0 ? "+" : "") + (v * 100).toFixed(d) + "%" : "–";
const el = (tag, attrs, parent) => {
  const n = document.createElementNS(NS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
};
const CL = {up: "var(--up)", down: "var(--down)", blue: "var(--blue)", acc: "var(--acc)", ink: "var(--ink)"};

function axes(svg, W, H, m, xs, ys, yFmt, xFmt) {
  const n = 5;
  for (let i = 0; i <= n; i++) {
    const y = m.t + (H - m.t - m.b) * i / n;
    el("line", {x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: "currentColor",
      "stroke-opacity": i === n ? 0.28 : 0.09}, svg);
    const t = el("text", {x: m.l - 8, y: y + 4, "text-anchor": "end", "font-size": 11,
      fill: "currentColor", "fill-opacity": 0.6}, svg);
    t.textContent = yFmt(ys[n - i]);
  }
  xs.forEach((x, i) => {
    const t = el("text", {x: m.l + (W - m.l - m.r) * i / (xs.length - 1), y: H - m.b + 16,
      "text-anchor": "middle", "font-size": 11, fill: "currentColor", "fill-opacity": 0.6}, svg);
    t.textContent = xFmt(x);
  });
}

function lineChart(id, series, opts) {
  const svg = document.getElementById(id);
  svg.innerHTML = "";
  const W = 960, H = opts.h || 420, m = opts.m || {l: 62, r: 90, t: 16, b: 30};
  const all = series.flatMap(s => s.points.map(p => p[1]));
  let lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
  const log = opts.log;
  const lv = v => log ? Math.log(v) : v;
  const ylo = log ? lv(lo) : Math.min(lo, 0), yhi = lv(hi);
  const pad = (yhi - ylo) * 0.04 || 0.1;
  const y0 = ylo - pad * (log ? 0 : 1), y1 = yhi + pad;
  const dates = series[0].points.map(p => p[0]);
  const x0 = new Date(dates[0]).getTime(), x1 = new Date(dates[dates.length - 1]).getTime();
  const X = t => m.l + (W - m.l - m.r) * (t - x0) / (x1 - x0);
  const Y = v => m.t + (H - m.t - m.b) * (1 - (lv(v) - y0) / (y1 - y0));
  const yvals = []; for (let i = 0; i <= 5; i++) yvals.push(Math.exp ? (log ? Math.exp(y0 + (y1 - y0) * i / 5) : y0 + (y1 - y0) * i / 5) : 0);
  const xyear = []; const yr0 = new Date(x0).getFullYear();
  for (let y = Math.ceil(yr0 / 2) * 2; y <= new Date(x1).getFullYear(); y += 2) xyear.push(new Date(y + "-01-01").getTime());
  axes(svg, W, H, m, xyear, yvals, v => fmt(v, 2), t => new Date(t).getFullYear());
  series.forEach(s => {
    const d = s.points.map(p => (X(new Date(p[0]).getTime())) + " " + Y(p[1])).join(" ");
    el("polyline", {points: d, fill: "none", stroke: s.color, "stroke-width": s.width || 2,
      "stroke-opacity": s.opacity || 1, "stroke-linejoin": "round"}, svg);
  });
  // legend right side
  let ly = m.t + 8;
  series.forEach(s => {
    el("line", {x1: W - m.r + 10, x2: W - m.r + 26, y1: ly, y2: ly, stroke: s.color, "stroke-width": 2.5}, svg);
    const t = el("text", {x: W - m.r + 30, y: ly + 4, "font-size": 11.5, fill: "currentColor", "fill-opacity": 0.75}, svg);
    t.textContent = s.name;
    ly += 18;
  });
}

function barChart(id, labels, series, opts) {
  const svg = document.getElementById(id);
  svg.innerHTML = "";
  const W = 960, H = opts.h || 360, m = {l: 62, r: 24, t: 18, b: 46};
  const all = series.flatMap(s => s.values);
  const lo = Math.min.apply(null, all.concat([0])), hi = Math.max.apply(null, all);
  const Y = v => m.t + (H - m.t - m.b) * (1 - (v - lo) / (hi - lo || 1));
  const bw = (W - m.l - m.r) / labels.length;
  // grid
  for (let i = 0; i <= 5; i++) {
    const v = lo + (hi - lo) * i / 5;
    const y = Y(v);
    el("line", {x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: "currentColor",
      "stroke-opacity": v === 0 ? 0.35 : 0.09}, svg);
    const t = el("text", {x: m.l - 8, y: y + 4, "text-anchor": "end", "font-size": 11,
      fill: "currentColor", "fill-opacity": 0.6}, svg);
    t.textContent = (v * 100).toFixed(0) + "%";
  }
  labels.forEach((lab, i) => {
    const t = el("text", {x: m.l + bw * (i + 0.5), y: H - m.b + 16, "text-anchor": "middle",
      "font-size": 11, fill: "currentColor", "fill-opacity": 0.6}, svg);
    t.textContent = lab;
  });
  series.forEach((s, si) => {
    const w = bw * 0.34;
    s.values.forEach((v, i) => {
      const x = m.l + bw * (i + 0.5) - (s.values.length * w) / 2 + si * w;
      const y = Math.min(Y(v), Y(0)), h = Math.abs(Y(v) - Y(0));
      el("rect", {x: x, y: y, width: w - 3, height: h, rx: 2, fill: s.color, "fill-opacity": 0.8}, svg);
    });
  });
  let lx = m.l;
  series.forEach(s => {
    el("rect", {x: lx, y: 2, width: 12, height: 9, rx: 2, fill: s.color, "fill-opacity": 0.85}, svg);
    const t = el("text", {x: lx + 16, y: 11, "font-size": 11.5, fill: "currentColor", "fill-opacity": 0.7}, svg);
    t.textContent = s.name;
    lx += 16 + s.name.length * 13;
  });
}

function render() {
  const R = DATA.research, M = R.monthly, Wk = R.weekly;
  const lastDate = Object.keys(DATA.nav.bench).slice(-1)[0];
  document.getElementById("sub").textContent =
    "小市值 + 价值/质量/成长因子的指数增强组合 · 956 只中小综指成分股 · 回测 " +
    DATA.meta.start + " ~ " + lastDate;
  const tags = ["月度调仓", "周度调仓", "TopN 等权", "次日开盘执行", "单边成本 0.15%", "PIT 财报"];
  document.getElementById("tags").innerHTML = tags.map(t => '<span class="tag">' + t + '</span>').join("");

  // ---------------- KPI
  const g = (v, f, t, n) => ({variant: v, freq: f, topn: t, ...n});
  const mainM = DATA.grid.find(x => x.variant === "multi" && x.freq === "M" && x.topn === 50);
  const mainW = DATA.grid.find(x => x.variant === "multi" && x.freq === "W" && x.topn === 50);
  const sizeOnly = DATA.grid.find(x => x.variant === "size_only" && x.freq === "M");
  const kp = [
    ["主策略年化 (月)", pct(mainM.cagr, 2), "2009-01 ~ " + mainM.end],
    ["年化超额 (vs 指数)", spct(mainM.excess_cagr, 2), "指数 " + pct(mainM.bench_cagr, 2)],
    ["信息比率 IR", fmt(mainM.ir, 2), "跟踪误差 " + pct(mainM.te, 1)],
    ["最大回撤", pct(mainM.mdd, 1), "夏普 " + fmt(mainM.sharpe, 2)],
    ["年化换手 (单边)", pct(mainM.turnover_annual, 0), "月度调仓"],
    ["周度调仓年化", pct(mainW.cagr, 2), "超额 " + spct(mainW.excess_cagr, 2)],
    ["纯小市值年化", pct(sizeOnly.cagr, 2), "超额 " + spct(sizeOnly.excess_cagr, 2)],
  ];
  document.getElementById("kpis").innerHTML = kp.map(x =>
    '<li><div class="kpi-label">' + x[0] + '</div><div class="kpi-value">' + x[1] +
    '</div><div class="kpi-note">' + x[2] + '</div></li>').join("");

  // ---------------- IC table
  const wmap = {}; Wk.ic.forEach(x => wmap[x.factor] = x);
  const tb = document.querySelector("#t-ic tbody");
  M.ic.forEach(x => {
    const w = wmap[x.factor] || {};
    const tr = document.createElement("tr");
    tr.innerHTML = '<th scope="row">' + x.label + '</th><td>' + fmt(x.ic_mean, 3) + '</td><td>' +
      fmt(x.ic_ir, 2) + '</td><td>' + fmt(x.t_stat, 1) + '</td><td>' + pct(x.ic_pos_ratio, 0) +
      '</td><td>' + x.n_periods + '</td><td>' + fmt(w.ic_mean, 3) + '</td><td>' + fmt(w.ic_ir, 2) + '</td>';
    if (["size", "bp", "sp", "cfp"].includes(x.factor)) tr.className = "key";
    tb.appendChild(tr);
  });

  // ---------------- 分层图
  const keys = ["size", "bp", "sp", "cfp", "ep", "roe"];
  const colors = [CL.up, CL.blue, CL.acc, CL.down, "var(--ink-2)", "var(--blue)"];
  const series = keys.map((k, i) => {
    const rec = M.quantile.find(x => x.factor === k);
    return {name: rec.label, color: colors[i], values: [1,2,3,4,5].map(q => rec.groups[String(q)].mean_ret)};
  });
  barChart("chart-q", ["Q1", "Q2", "Q3", "Q4", "Q5"], series, {h: 380});

  // ---------------- 净值
  const nav = DATA.nav;
  const toPts = obj => Object.entries(obj).map(([d, v]) => [d, v]);
  lineChart("chart-nav", [
    {name: "主策略 (月)", color: CL.up, width: 2.4, points: toPts(nav.main)},
    {name: "主策略 (周)", color: CL.acc, width: 1.8, points: toPts(nav.main_w)},
    {name: "等权基准", color: CL.ink, width: 1.4, opacity: 0.55, points: toPts(nav.eq)},
    {name: "399101 指数", color: CL.blue, width: 1.6, points: toPts(nav.bench)},
  ], {log: true, h: 430});
  document.getElementById("legend-nav").innerHTML =
    '<span><i style="background:var(--up)"></i>主策略(月)</span>' +
    '<span><i style="background:var(--acc)"></i>主策略(周)</span>' +
    '<span><i style="background:var(--ink);opacity:.55"></i>等权基准</span>' +
    '<span><i style="background:var(--blue)"></i>399101 指数</span>';
  const dd = Object.entries(DATA.dd).map(([d, v]) => [d, v]);
  lineChart("chart-dd", [{name: "回撤", color: CL.down, width: 1.6, points: dd}],
    {h: 210, m: {l: 62, r: 24, t: 14, b: 26}});

  // ---------------- 年度
  const yrs = DATA.yearly;
  barChart("chart-year", yrs.map(x => x.year), [
    {name: "主策略(综合)", color: CL.up, values: yrs.map(x => x.strat)},
    {name: "纯小市值", color: CL.acc, values: yrs.map(x => x.size)},
    {name: "399101", color: CL.blue, values: yrs.map(x => x.bench)},
  ], {h: 360});
  document.querySelector("#t-year tbody").innerHTML = yrs.map(x =>
    '<tr><th scope="row">' + x.year + '</th><td class="' + (x.strat >= 0 ? "pos" : "neg") + '">' +
    spct(x.strat) + '</td><td>' + spct(x.size) + '</td><td>' + spct(x.bench) + '</td><td class="' +
    (x.strat - x.bench >= 0 ? "pos" : "neg") + '">' + spct(x.strat - x.bench) + '</td></tr>').join("");
  document.querySelector("#t-sub tbody").innerHTML = DATA.subperiod.map(x =>
    '<tr><th scope="row">' + x.label + '</th><td>' + pct(x.cagr) + '</td><td>' + pct(x.bench_cagr) +
    '</td><td class="' + (x.excess >= 0 ? "pos" : "neg") + '">' + spct(x.excess) + '</td>' +
    '<td>' + pct(x.size_cagr) + '</td><td class="' + (x.size_excess >= 0 ? "pos" : "neg") + '">' +
    spct(x.size_excess) + '</td><td>' + pct(x.vol) + '</td><td class="neg">' + pct(x.mdd) +
    '</td><td>' + fmt(x.ir, 2) + '</td></tr>').join("");

  // ---------------- 变体 / TopN / 成本
  const lab = DATA.labels;
  const grid = DATA.grid.filter(x => x.topn === 50);
  const fmtRow = (x, name, freq, tn) =>
    '<tr' + (x.variant === "multi" ? ' class="key"' : '') + '><th scope="row">' + name + '</th><td>' +
    freq + '</td>' + (tn ? '<td>' + tn + '</td>' : '') +
    '<td>' + pct(x.cagr) + '</td><td class="' + (x.excess_cagr >= 0 ? "pos" : "neg") + '">' +
    spct(x.excess_cagr) + '</td>' + (tn ? '' : '<td>' + pct(x.vol) + '</td>') +
    '<td class="neg">' + pct(x.mdd) + '</td><td>' + fmt(x.ir, 2) + '</td>' +
    (tn ? '' : '<td>' + pct(x.turnover_annual, 0) + '</td>') + '</tr>';
  let gridHtml = grid.map(x => fmtRow(x, lab[x.variant], x.freq === "M" ? "月" : "周")).join("");
  ["M", "W"].forEach(f => {
    const b = DATA.bench_equal_weight[f];
    gridHtml += '<tr><th scope="row" style="color:var(--ink-2)">等权全部成分股 (参照)</th><td>' +
      (f === "M" ? "月" : "周") + '</td><td>' + pct(b.cagr) + '</td><td class="' +
      (b.excess_cagr >= 0 ? "pos" : "neg") + '">' + spct(b.excess_cagr) + '</td><td>' +
      pct(b.vol) + '</td><td class="neg">' + pct(b.mdd) + '</td><td>' + fmt(b.ir, 2) +
      '</td><td>–</td></tr>';
  });
  document.querySelector("#t-grid tbody").innerHTML = gridHtml;
  const topn = DATA.grid.filter(x => x.topn !== 50 && ["size_value", "multi"].includes(x.variant));
  document.querySelector("#t-topn tbody").innerHTML = topn.map(x =>
    '<tr><th scope="row">' + lab[x.variant] + '</th><td>' + (x.freq === "M" ? "月" : "周") +
    '</td><td>' + x.topn + '</td><td>' + pct(x.cagr) + '</td><td class="' +
    (x.excess_cagr >= 0 ? "pos" : "neg") + '">' + spct(x.excess_cagr) + '</td><td class="neg">' +
    pct(x.mdd) + '</td><td>' + fmt(x.ir, 2) + '</td><td>' + pct(x.turnover_annual, 0) +
    '</td></tr>').join("");
  document.querySelector("#t-wsens tbody").innerHTML = DATA.weight_sensitivity.map(x =>
    '<tr' + (Math.abs(x.size_weight - 0.35) < 1e-6 ? ' class="key"' : '') +
    '><th scope="row">' + (x.size_weight * 100).toFixed(0) + '%</th><td>' + pct(x.cagr) +
    '</td><td class="' + (x.excess_cagr >= 0 ? "pos" : "neg") + '">' + spct(x.excess_cagr) +
    '</td><td>' + pct(x.vol) + '</td><td class="neg">' + pct(x.mdd) + '</td><td>' + fmt(x.ir, 2) +
    '</td><td>' + pct(x.turnover_annual, 0) + '</td></tr>').join("");
  document.querySelector("#t-cost tbody").innerHTML = DATA.cost_sensitivity.map(x =>
    '<tr><th scope="row">' + (x.freq === "M" ? "月度" : "周度") + '</th><td>' +
    (x.cost_side * 100).toFixed(3) + '%</td><td>' + pct(x.cagr) + '</td><td class="' +
    (x.excess_cagr >= 0 ? "pos" : "neg") + '">' + spct(x.excess_cagr) + '</td><td class="neg">' +
    pct(x.mdd) + '</td><td>' + fmt(x.ir, 2) + '</td></tr>').join("");

  // ---------------- 持仓
  const L = DATA.latest;
  document.getElementById("latest-hint").textContent =
    "信号日 " + L.signal + "，执行日 " + L.exec + "，当期可交易候选 " + L.n_eligible + " 只";
  document.querySelector("#t-latest tbody").innerHTML = L.top.slice(0, 20).map(x =>
    '<tr><th scope="row">' + x.code + '</th><td style="text-align:left">' + x.name + '</td>' +
    '<td style="text-align:left">' + (x.industry || "").split(" ").slice(0, 1) + '</td><td>' +
    fmt(x.float_cap_yi, 1) + '</td><td>' + fmt(x.bp, 2) + '</td><td>' + fmt(x.ep, 3) + '</td><td>' +
    fmt(x.roe, 1) + '%</td><td>' + fmt(x.np_g, 0) + '%</td><td>' + fmt(x.score, 2) + '</td></tr>').join("");

  // ---------------- 结论
  const n = [];
  const w = sw => DATA.weight_sensitivity.find(x => Math.abs(x.size_weight - sw) < 1e-6);
  const icSize = M.ic.find(x => x.factor === "size"), icBp = M.ic.find(x => x.factor === "bp");
  const icRoe = M.ic.find(x => x.factor === "roe"), icGpm = M.ic.find(x => x.factor === "gpm");
  const qSize = M.quantile.find(x => x.factor === "size"), qBp = M.quantile.find(x => x.factor === "bp");
  n.push("<b>小市值是这个池子里最强的因子。</b>月度 Rank IC 均值 " + fmt(icSize.ic_mean, 3) +
    "（IR " + fmt(icSize.ic_ir, 2) + "，IC>0 占比 " + pct(icSize.ic_pos_ratio, 0) + "），五分组 Q5−Q1 月均差 " +
    pct(qSize.top_minus_bottom, 2) + "；BP 紧随其后（IC " + fmt(icBp.ic_mean, 3) + "，Q5−Q1 " +
    pct(qBp.top_minus_bottom, 2) + "）。");
  n.push("<b>财务因子分化明显。</b>BP、SP、CFP、EP 等价值/现金流派生因子有效，但 ROE（IC " +
    fmt(icRoe.ic_mean, 3) + "）、毛利率（IC " + fmt(icGpm.ic_mean, 3) + "）、负债率、成长类因子在中小盘池子里几乎没有区分度，" +
    "把它们加进组合只能略微分散风险，不能提高收益——这也是主策略只给小权重的原因。");
  n.push("<b>主策略（小市值35%+价值/质量/成长，Top50，月度）：</b>年化 " + pct(mainM.cagr, 2) +
    "、指数年化 " + pct(mainM.bench_cagr, 2) + "、年化超额 " + spct(mainM.excess_cagr, 2) +
    "、IR " + fmt(mainM.ir, 2) + "、最大回撤 " + pct(mainM.mdd, 1) + "；年化单边换手仅 " +
    pct(mainM.turnover_annual, 0) + "，交易成本对其影响有限（0.05%→0.4%/边时年化 " +
    pct(DATA.cost_sensitivity.find(x => x.freq === "M" && x.cost_side === 0.0005).cagr, 2) + "→" +
    pct(DATA.cost_sensitivity.find(x => x.freq === "M" && x.cost_side === 0.004).cagr, 2) + "）。");
  n.push("<b>小市值权重越高，样本内收益/IR 越好，但不是越高越好：</b>权重从 0% 提到 80%，年化 " +
    pct(w(0).cagr, 2) + "→" + pct(w(0.8).cagr, 2) + "，IR " + fmt(w(0).ir, 2) + "→" + fmt(w(0.8).ir, 2) +
    "；纯小市值（100%）IR 反而回落到 " + fmt(w(1).ir, 2) + "，且分散度更差、容量更小。" +
    "综合收益、回撤、容量的平衡，建议把「小市值 50%~65% + 财务因子 35%~50%」作为实盘起点。");
  n.push("<b>周度调仓不如月度。</b>主策略周频年化 " + pct(mainW.cagr, 2) + "、超额 " + spct(mainW.excess_cagr, 2) +
    "，但 IR 只有 " + fmt(mainW.ir, 2) + "（月度 " + fmt(mainM.ir, 2) + "），年化换手 " +
    pct(mainW.turnover_annual, 0) + " vs 月度 " + pct(mainM.turnover_annual, 0) +
    "，且回撤 " + pct(mainW.mdd, 1) + "，周频只是把 alpha 提前兑现、增加摩擦。");
  n.push("<b>最重要的局限是幸存者偏差：</b>股票池是 2026-12-01 的现存成分股（956 只），历史上被剔除/退市的股票不在样本里；" +
    "中小盘退市/被剔除者中不乏长期大跌股，因此小市值因子的真实超额会明显低于回测。此外还有：无历史 ST 标记、未模拟跌停无法卖出、" +
    "未考虑涨跌停板的买入限制之外的流动性冲击、单一市场样本（2009-2026 含两轮小盘牛熊）、因子权重为样本内选择。" +
    "结论应理解为「方向性有效 + 排序合理」，不宜直接当作可实现收益。");
  document.getElementById("notes").innerHTML = n.map(x => "<li>" + x + "</li>").join("");
}
render();
</script>
</body>
</html>
"""


def main():
    payload = json.load(open(os.path.join(OUT, "enh399101_payload.json"), encoding="utf-8"))
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    path = os.path.join(OUT, "399101_enhance_report.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()