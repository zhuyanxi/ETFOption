# -*- coding: utf-8 -*-
"""Render the backtest result as a single self-contained HTML page."""
import argparse
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
MAIN_TAG = "bt_2015-03-02_2026-11-27_30d_calendar"

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>510050 认沽牛市价差 · 30 天滚动回测</title>
<style>
  :root{
    --bg:#f6f6f4; --panel:#ffffff; --ink:#1c1c1a; --ink-2:#5b5b57; --line:#e2e1dc;
    --up:#c62828; --down:#2e7d32; --accent:#8a6d3b; --focus:#1d4ed8;
    --radius:10px;
  }
  @media (prefers-color-scheme: dark){
    :root{ --bg:#141413; --panel:#1d1d1b; --ink:#f0efea; --ink-2:#a8a79f; --line:#33322e;
           --up:#ff6b6b; --down:#4ade80; --accent:#d4b483; --focus:#93c5fd; }
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    background:var(--bg); color:var(--ink);
    font:15px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,sans-serif;
    padding:0 20px 64px;
  }
  a{color:inherit}
  .skip{position:absolute;left:-9999px;top:0;background:var(--panel);padding:10px 14px;border-radius:8px;z-index:9}
  .skip:focus{left:16px;top:12px}
  :focus-visible{outline:3px solid var(--focus);outline-offset:2px}
  header.page{max-width:1180px;margin:0 auto;padding:40px 0 8px}
  h1{font-size:clamp(22px,3vw,32px);margin:0 0 6px;letter-spacing:.5px}
  .sub{color:var(--ink-2);margin:0}
  nav.toc{max-width:1180px;margin:18px auto 0;display:flex;flex-wrap:wrap;gap:8px}
  nav.toc a{
    text-decoration:none;font-size:13px;color:var(--ink-2);border:1px solid var(--line);
    background:var(--panel);padding:5px 10px;border-radius:999px
  }
  nav.toc a:hover{color:var(--ink);border-color:var(--accent)}
  main{max-width:1180px;margin:0 auto}
  section{margin-top:34px}
  h2{font-size:17px;margin:0 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:600}
  h2 .hint{font-size:12.5px;color:var(--ink-2);font-weight:400;margin-left:8px}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px}
  /* KPI */
  ul.kpis{list-style:none;margin:0;padding:0;display:grid;gap:12px;
    grid-template-columns:repeat(auto-fit,minmax(168px,1fr))}
  ul.kpis li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
  .kpi-label{font-size:12.5px;color:var(--ink-2);margin-bottom:4px}
  .kpi-value{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums;letter-spacing:.3px}
  .kpi-note{font-size:12px;color:var(--ink-2);margin-top:2px}
  .pos{color:var(--up)} .neg{color:var(--down)}
  /* charts */
  figure{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:14px 14px 6px}
  figure svg{display:block;width:100%;height:auto;overflow:visible}
  figcaption{color:var(--ink-2);font-size:12.5px;padding:8px 2px 6px}
  .chart-grid{display:grid;gap:16px;grid-template-columns:1fr}
  @media (min-width:900px){ .chart-grid.two{grid-template-columns:1fr 1fr} }
  /* tables */
  .table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:520px;container-type:inline-size;
    background:var(--panel);border:1px solid var(--line);border-radius:var(--radius)}
  table{border-collapse:separate;border-spacing:0;width:100%;font-size:13.5px}
  caption{text-align:left;color:var(--ink-2);font-size:12.5px;padding:10px 14px 0}
  thead th{position:sticky;inset-block-start:0;z-index:1;background:var(--panel);
    text-align:left;font-weight:600;color:var(--ink-2);font-size:12.5px;white-space:nowrap;
    padding:10px 12px;border-bottom:1px solid var(--line)}
  tbody td,tbody th{padding:8px 12px;border-bottom:1px solid var(--line);white-space:nowrap;
    font-variant-numeric:tabular-nums}
  tbody th{position:sticky;inset-inline-start:0;background:var(--panel);text-align:left;font-weight:500}
  tbody tr:hover td,tbody tr:hover th{background:color-mix(in srgb, var(--accent) 8%, transparent)}
  tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
  .num{text-align:right}
  .tag{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:999px;
    padding:0 6px;color:var(--ink-2);margin-left:4px}
  .tag.warn{border-color:var(--accent);color:var(--accent)}
  @container (width < 620px){
    table,thead,tbody,tr,th,td{display:block}
    thead{display:none}
    caption{display:block;width:100%;padding:10px 12px 6px;box-sizing:border-box}
    tbody tr{padding:8px 12px 10px;border-bottom:1px solid var(--line)}
    tbody tr:last-child{border-bottom:0}
    tbody td,tbody th{white-space:normal;padding:3px 0;border:0;display:flex;gap:12px;
      align-items:baseline;background:none}
    tbody td::before,tbody th::before{content:var(--label,"");color:var(--ink-2);font-size:12px;
      flex:0 0 92px;min-width:92px}
    tbody th{position:static;font-weight:600}
    tbody td.num{text-align:left}
    .table-wrapper{max-block-size:70vh}
  }
  details{border:1px solid var(--line);border-radius:var(--radius);background:var(--panel);padding:12px 16px}
  details summary{cursor:pointer;font-weight:600}
  details ul{margin:10px 0 0;padding-left:20px;color:var(--ink-2)}
  details li{margin:4px 0}
  footer{max-width:1180px;margin:44px auto 0;color:var(--ink-2);font-size:12.5px;
    border-top:1px solid var(--line);padding-top:14px}
  .foot-links a{margin-right:14px}
  .legend{display:flex;gap:16px;font-size:12px;color:var(--ink-2);padding:0 2px 4px}
  .legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
</style>
</head>
<body>
<a class="skip" href="#main">跳到主要内容</a>

<header class="page">
  <h1 id="page-title">510050 上证50ETF · 认沽期权牛市价差 · 滚动回测</h1>
  <p class="sub" id="param-line">参数载入中…</p>
</header>

<nav class="toc" aria-label="页内导航">
  <a href="#kpi">核心指标</a>
  <a href="#equity">累计盈亏</a>
  <a href="#daily">每日盈亏</a>
  <a href="#yearly">分年度</a>
  <a href="#mtable-h">分月</a>
  <a href="#variants">参数敏感性</a>
  <a href="#rounds">交易明细</a>
  <a href="#notes">口径与局限</a>
</nav>

<main id="main">
  <section id="kpi" aria-labelledby="kpi-h">
    <h2 id="kpi-h">核心指标<span class="hint">每轮固定 1 张价差（卖 1 张 ATM 认沽 + 买 1 张低 0.1 元认沽）</span></h2>
    <ul class="kpis" id="kpi-list"></ul>
  </section>

  <section id="equity" aria-labelledby="equity-h">
    <h2 id="equity-h">累计盈亏曲线<span class="hint">以收盘价逐日盯市，单位：元/张价差</span></h2>
    <figure>
      <svg id="chart-equity" role="img" aria-label="累计盈亏随时间变化的折线图" viewBox="0 0 960 320" preserveAspectRatio="xMidYMid meet"></svg>
      <figcaption id="cap-equity"></figcaption>
    </figure>
  </section>

  <section id="daily" aria-labelledby="daily-h">
    <h2 id="daily-h">每日盈亏<span class="hint">逐日盯市，红色为盈利、绿色为亏损</span></h2>
    <figure>
      <svg id="chart-daily" role="img" aria-label="每日盈亏柱状图" viewBox="0 0 960 280" preserveAspectRatio="xMidYMid meet"></svg>
      <figcaption id="cap-daily"></figcaption>
    </figure>
  </section>

  <div class="chart-grid two">
    <section id="yearly" aria-labelledby="yearly-h">
      <h2 id="yearly-h">分年度盈亏</h2>
      <figure>
        <svg id="chart-yearly" role="img" aria-label="分年度盈亏柱状图" viewBox="0 0 480 280" preserveAspectRatio="xMidYMid meet"></svg>
        <figcaption>图表的数据表版本见下方"分年度统计"。</figcaption>
      </figure>
    </section>
    <section id="dist" aria-labelledby="dist-h">
      <h2 id="dist-h">单轮盈亏分布</h2>
      <figure>
        <svg id="chart-dist" role="img" aria-label="单轮盈亏直方图" viewBox="0 0 480 280" preserveAspectRatio="xMidYMid meet"></svg>
        <figcaption id="dist-caption"></figcaption>
      </figure>
    </section>
  </div>

  <section aria-labelledby="ytable-h">
    <h2 id="ytable-h">分年度统计</h2>
    <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="ytable-h">
      <table id="table-yearly">
        <caption>逐年：轮数、盈亏、胜率、平均每轮</caption>
        <thead><tr>
          <th scope="col">年份</th><th scope="col" class="num">轮数</th><th scope="col" class="num">盈亏(元)</th>
          <th scope="col" class="num">胜率</th><th scope="col" class="num">平均每轮(元)</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section aria-labelledby="mtable-h">
    <h2 id="mtable-h">分月统计<span class="hint">累计盈亏曲线的数据表版本</span></h2>
    <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="mtable-h">
      <table id="table-monthly">
        <caption>逐月 PnL 与月末累计</caption>
        <thead><tr>
          <th scope="col">月份</th><th scope="col" class="num">当月盈亏(元)</th>
          <th scope="col" class="num">累计盈亏(元)</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section id="variants" aria-labelledby="variants-h">
    <h2 id="variants-h"><span id="variants-title">参数敏感性</span><span class="hint" id="variants-hint">同样的规则，只改持有期</span></h2>
    <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="variants-h">
      <table id="table-variants">
        <caption id="variants-caption">持有期对比</caption>
        <thead><tr>
          <th scope="col">策略 / 持有期</th><th scope="col" class="num">轮数</th>
          <th scope="col" class="num">总盈亏(元)</th><th scope="col" class="num">胜率</th>
          <th scope="col" class="num">盈亏比</th><th scope="col" class="num">最大回撤(元)</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section id="fees" aria-labelledby="fees-h">
    <h2 id="fees-h">手续费敏感性<span class="hint" id="fee-hint"></span></h2>
    <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="fees-h">
      <table id="table-fees">
        <caption id="fee-caption"></caption>
        <thead><tr>
          <th scope="col">费率(元/张/边)</th><th scope="col" class="num">总手续费(元)</th>
          <th scope="col" class="num">净盈亏(元)</th><th scope="col" class="num">胜率</th>
          <th scope="col" class="num">盈亏比</th><th scope="col" class="num">最大回撤(元)</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section id="rounds" aria-labelledby="rounds-h">
    <h2 id="rounds-h">交易明细<span class="hint">共 <span id="round-count">–</span> 轮，按时间排序</span></h2>
    <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="rounds-h">
      <table id="table-rounds">
        <caption>每一轮的选约、权利金与盈亏（价格单位：元/份；盈亏单位：元/张价差）</caption>
        <thead><tr>
          <th scope="col">#</th><th scope="col">开仓</th><th scope="col">平仓</th><th scope="col">到期日</th>
          <th scope="col" class="num">持有天</th><th scope="col" class="num">标的收盘</th>
          <th scope="col" class="num">卖 K</th><th scope="col" class="num">买 K</th>
          <th scope="col" class="num">权利金(元)</th><th scope="col" class="num">成本(元)</th>
          <th scope="col" class="num">盈亏(元)</th><th scope="col" class="num">收益/风险</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section id="notes" aria-labelledby="notes-h">
    <h2 id="notes-h">口径与局限</h2>
    <details open>
      <summary>回测假设（建议先看）</summary>
      <ul id="notes-list"></ul>
    </details>
  </section>
</main>

<footer>
  <p class="foot-links">
    <a id="link-rounds" href="#" download>下载逐轮明细 CSV</a>
    <a id="link-daily" href="#" download>下载每日盈亏 CSV</a>
    <a href="../README.md">数据库说明</a>
  </p>
  <p>数据源：510050_options.sqlite（ETF 日线与期权日线均取收盘价）。本页为单文件离线报告，不含外部依赖。</p>
</footer>

<script>
const DATA = __PAYLOAD__;
const NS = "http://www.w3.org/2000/svg";
const fmt = (v, d = 0) => v == null ? "–" : v.toLocaleString("zh-CN", {minimumFractionDigits: d, maximumFractionDigits: d});
const fmtAuto = v => v == null ? "–" : (Math.abs(v) < 10 && v !== 0 ? fmt(v, 1) : fmt(v, 0));
const pct = v => v == null ? "–" : (v * 100).toFixed(1) + "%";
const sgn = v => v > 0 ? "pos" : (v < 0 ? "neg" : "");

function el(tag, attrs, parent){
  const n = document.createElementNS(NS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
}
function niceTicks(min, max, count = 5){
  if (min === max) { min -= 1; max += 1; }
  const span = max - min, step0 = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const norm = step0 / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10) * mag;
  const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step;
  const ticks = [];
  for (let v = lo; v <= hi + step * 0.5; v += step) ticks.push(+v.toFixed(10));
  return {lo, hi, ticks};
}

function drawAxes(svg, W, H, m, yMin, yMax, xLabels){
  const {lo, hi, ticks} = niceTicks(yMin, yMax, 5);
  const y = v => H - m.b - (v - lo) / (hi - lo) * (H - m.t - m.b);
  const x = i => m.l + (i + 0.5) / Math.max(1, xLabels.length) * (W - m.l - m.r);
  // horizontal grid + y labels
  ticks.forEach(t => {
    el("line", {x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), stroke: "currentColor",
                "stroke-opacity": t === 0 ? 0.35 : 0.12, "stroke-width": 1}, svg);
    const tx = el("text", {x: m.l - 8, y: y(t) + 4, "text-anchor": "end",
                           "font-size": 11, fill: "currentColor", "fill-opacity": 0.55}, svg);
    tx.textContent = fmt(t);
  });
  // x labels
  const n = xLabels.length, stepLbl = Math.max(1, Math.round(n / 6));
  xLabels.forEach((lab, i) => {
    if (i % stepLbl !== 0 && i !== n - 1) return;
    const tx = el("text", {x: x(i), y: H - m.b + 16, "text-anchor": "middle",
                           "font-size": 11, fill: "currentColor", "fill-opacity": 0.55}, svg);
    tx.textContent = lab;
  });
  return {y, x, lo, hi};
}

function lineChart(svg, points, opts){
  const W = 960, H = 320, m = {l: 64, r: 18, t: 18, b: 34};
  svg.innerHTML = "";
  const ys = points.map(p => p[1]);
  const ax = drawAxes(svg, W, H, m, Math.min(0, ...ys), Math.max(0, ...ys), points.map(p => p[0]));
  const d = points.map((p, i) => (i ? "L" : "M") + ax.x(i).toFixed(1) + "," + ax.y(p[1]).toFixed(1)).join(" ");
  const base = ax.y(0);
  el("path", {d: d + ` L${ax.x(points.length - 1).toFixed(1)},${base} L${ax.x(0).toFixed(1)},${base} Z`,
              fill: opts.fill, "fill-opacity": 0.16, stroke: "none"}, svg);
  el("path", {d, fill: "none", stroke: opts.color, "stroke-width": 1.8,
              "stroke-linejoin": "round", "stroke-linecap": "round"}, svg);
  // max drawdown marker
  if (opts.markIdx != null && opts.markIdx >= 0 && opts.markIdx < points.length){
    const p = points[opts.markIdx];
    const cx = ax.x(opts.markIdx), cy = ax.y(p[1]);
    el("line", {x1: cx, x2: cx, y1: cy, y2: cy - 30, stroke: "currentColor",
                "stroke-opacity": 0.35, "stroke-dasharray": "3 3"}, svg);
    el("circle", {cx, cy, r: 4, fill: opts.color}, svg);
    const anchor = cx > W - 200 ? "end" : "start";
    const tx = cx + (anchor === "end" ? -8 : 8), ty = cy - 34;
    const label = "最大回撤 " + fmt(opts.maxDD) + " 元";
    const bg = el("rect", {x: anchor === "end" ? tx - label.length * 7.4 - 6 : tx - 6,
                           y: ty - 13, width: label.length * 7.4 + 12, height: 18,
                           rx: 4, fill: "var(--panel)", "fill-opacity": 0.85}, svg);
    const t = el("text", {x: tx, y: ty, "text-anchor": anchor,
                          "font-size": 11.5, fill: "currentColor", "fill-opacity": 0.85}, svg);
    t.textContent = label;
  }
}

function barChart(svg, points, opts){
  const W = opts.w || 960, H = opts.h || 280, m = {l: 60, r: 16, t: 16, b: 34};
  svg.innerHTML = "";
  const ys = points.map(p => p[1]);
  const ax = drawAxes(svg, W, H, m, Math.min(0, ...ys), Math.max(0, ...ys), points.map(p => p[0]));
  const bandW = (W - m.l - m.r) / points.length;
  const bw = Math.max(1, Math.min(opts.maxBar || 26, bandW * 0.72));
  const zero = ax.y(0);
  points.forEach((p, i) => {
    const cx = ax.x(i);
    const yv = ax.y(p[1]);
    const r = el("rect", {x: cx - bw / 2, y: Math.min(yv, zero), width: bw,
                          height: Math.max(1, Math.abs(yv - zero)),
                          fill: p[1] >= 0 ? "var(--up)" : "var(--down)", rx: 1}, svg);
    const t = el("title", {}, r);
    t.textContent = `${p[0]}：${fmt(p[1], 0)} 元`;
  });
}

function histChart(svg, values, opts){
  const W = 480, H = 280, m = {l: 56, r: 14, t: 16, b: 34};
  svg.innerHTML = "";
  const lo = Math.min(...values), hi = Math.max(...values);
  const bins = 18, step = (hi - lo) / bins || 1;
  const counts = new Array(bins).fill(0);
  values.forEach(v => {
    let b = Math.floor((v - lo) / step);
    if (b >= bins) b = bins - 1;
    if (b < 0) b = 0;
    counts[b]++;
  });
  const ax = drawAxes(svg, W, H, m, 0, Math.max(...counts), counts.map((_, i) => fmt(lo + step * i)));
  const bandW = (W - m.l - m.r) / bins;
  counts.forEach((c, i) => {
    const x0 = m.l + i * bandW;
    const center = lo + step * (i + 0.5);
    const h = (H - m.t - m.b) * c / Math.max(...counts);
    const r = el("rect", {x: x0 + 1.5, y: H - m.b - h, width: Math.max(1, bandW - 3), height: h,
                          fill: center >= 0 ? "var(--up)" : "var(--down)", "fill-opacity": 0.85, rx: 2}, svg);
    const t = el("title", {}, r);
    t.textContent = `${fmt(center - step / 2, 0)} ~ ${fmt(center + step / 2, 0)} 元：${c} 轮`;
  });
}

function kpi(label, value, note, cls){
  const li = document.createElement("li");
  li.innerHTML = `<div class="kpi-label">${label}</div>
    <div class="kpi-value ${cls || ""}">${value}</div>
    <div class="kpi-note">${note || ""}</div>`;
  return li;
}

function fillKpis(s){
  const list = document.getElementById("kpi-list");
  list.innerHTML = "";
  const items = [
    ["总盈亏", fmt(s.total_pnl) + " 元", `${s.rounds} 轮 · 平均 ${fmtAuto(s.avg_pnl)} 元/轮`, sgn(s.total_pnl)],
    ["胜率", pct(s.win_rate), `盈利 ${Math.round((s.win_rate || 0) * s.rounds)} 轮 / 共 ${s.rounds} 轮`, ""],
    ["盈亏比", s.profit_loss_ratio == null ? "–" : s.profit_loss_ratio.toFixed(2),
     `均盈 ${fmt(s.avg_win)} / 均亏 ${fmt(s.avg_loss)}`, ""],
    ["盈利因子", s.profit_factor == null ? "–" : s.profit_factor.toFixed(2),
     `总盈利 ${fmt(s.gross_profit)} / 总亏损 ${fmt(s.gross_loss)}`, ""],
    ["最大回撤", fmt(s.max_drawdown) + " 元", "累计盈亏曲线峰值回落", "neg"],
    ["单轮最佳 / 最差", fmt(s.best_round) + " / " + fmt(s.worst_round),
     "元/张价差", ""],
    ["平均收益/风险", pct(s.avg_return_on_risk), "每轮盈亏 ÷ 最大潜在亏损", ""],
    ["日均盈亏", fmtAuto(s.daily.avg) + " 元",
     `${s.daily.days} 个交易日 · 上涨日 ${pct(s.daily.positive_ratio)}`, sgn(s.daily.avg)],
  ];
  const creditSum = DATA.rounds.reduce((a, r) => a + (r.credit_yuan || 0), 0);
  items.push(["累计权利金收入", fmt(creditSum) + " 元",
              s.total_pnl != null && creditSum ? `总盈亏 ≈ 权利金的 ${(s.total_pnl / creditSum * 100).toFixed(1)}%` : "", ""]);
  items.forEach(([a, b, c, d]) => list.appendChild(kpi(a, b, c, d)));
}

function fillTables(s, rounds){
  const yb = document.querySelector("#table-yearly tbody");
  yb.innerHTML = "";
  Object.entries(s.yearly).forEach(([y, v]) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<th scope="row">${y}</th><td class="num">${v.rounds}</td>
      <td class="num ${sgn(v.pnl)}">${fmt(v.pnl)}</td><td class="num">${pct(v.win_rate)}</td>
      <td class="num">${fmt(v.pnl / v.rounds)}</td>`;
    yb.appendChild(tr);
  });

  const mb = document.querySelector("#table-monthly tbody");
  mb.innerHTML = "";
  let run = 0;
  Object.entries(s.monthly).forEach(([m, v]) => {
    run += v;
    const tr = document.createElement("tr");
    tr.innerHTML = `<th scope="row">${m}</th>
      <td class="num ${sgn(v)}">${fmt(v)}</td><td class="num ${sgn(run)}">${fmt(run)}</td>`;
    mb.appendChild(tr);
  });

  const vb = document.querySelector("#table-variants tbody");
  vb.innerHTML = "";
  DATA.variants.forEach((v, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<th scope="row">${v.label || (v.params.hold_days + " 天")}${i === 0 && DATA.meta.highlightFirst ? ' <span class="tag">本策略</span>' : ""}</th>
      <td class="num">${v.rounds}</td><td class="num ${sgn(v.total_pnl)}">${fmt(v.total_pnl)}</td>
      <td class="num">${pct(v.win_rate)}</td><td class="num">${v.profit_loss_ratio == null ? "–" : v.profit_loss_ratio.toFixed(2)}</td>
      <td class="num">${fmt(v.max_drawdown)}</td>`;
    vb.appendChild(tr);
  });

  const fb = document.querySelector("#table-fees tbody");
  fb.innerHTML = "";
  (DATA.feeVariants || []).forEach(v => {
    const fee = v.params.fee || 0;
    const tr = document.createElement("tr");
    tr.innerHTML = `<th scope="row">${fee.toFixed(1)}${fee === 0 ? ' <span class="tag">基准</span>' : ""}</th>
      <td class="num">${fmt(v.total_fee)}</td>
      <td class="num ${sgn(v.total_pnl)}">${fmt(v.total_pnl)}</td>
      <td class="num">${pct(v.win_rate)}</td>
      <td class="num">${v.profit_loss_ratio == null ? "–" : v.profit_loss_ratio.toFixed(2)}</td>
      <td class="num">${fmt(v.max_drawdown)}</td>`;
    fb.appendChild(tr);
  });

  const rb = document.querySelector("#table-rounds tbody");
  rb.innerHTML = "";
  const frag = document.createDocumentFragment();
  rounds.forEach((r, i) => {
    const tr = document.createElement("tr");
    const tags = [];
    if (r.truncated) tags.push('<span class="tag warn">期末截断</span>');
    if (Number(r.width_off_grid)) tags.push('<span class="tag warn">非0.1档</span>');
    if (Number(r.short_adj) || Number(r.long_adj)) tags.push('<span class="tag">调整合约</span>');
    tr.innerHTML = `
      <th scope="row">${i + 1}</th>
      <td>${r.entry_date}</td><td>${r.exit_date}</td><td>${r.expiry_date}${tags.join("")}</td>
      <td class="num">${r.days}</td><td class="num">${(r.underlying || 0).toFixed(3)}</td>
      <td class="num">${(r.atm_strike || 0).toFixed(3)}</td><td class="num">${(r.long_strike || 0).toFixed(3)}</td>
      <td class="num" title="${r.credit ? r.credit.toFixed(4) : "–"} 元/份 × ${fmt(r.unit_short_in)} 份/张">${fmt(r.credit_yuan, 0)}</td>
      <td class="num" title="${r.cost ? r.cost.toFixed(4) : "–"} 元/份 × ${fmt(r.unit_short_out)} 份/张">${fmt(r.cost_yuan, 0)}</td>
      <td class="num ${sgn(r.pnl_yuan)}">${fmt(r.pnl_yuan, 0)}</td>
      <td class="num">${r.return_on_risk == null ? "–" : (r.return_on_risk * 100).toFixed(1) + "%"}</td>`;
    frag.appendChild(tr);
  });
  rb.appendChild(frag);
  document.getElementById("round-count").textContent = rounds.length;

  // stacked-layout labels: take them from each table's own <thead>
  document.querySelectorAll("table").forEach(t => {
    const heads = [...t.querySelectorAll("thead th")].map(th => th.textContent.trim());
    if (!heads.length) return;
    t.querySelectorAll("tbody tr").forEach(tr => {
      [...tr.children].forEach((cell, i) =>
        cell.style.setProperty("--label", JSON.stringify(heads[i] || "")));
    });
  });
}

function fillNotes(s, p){
  const ul = document.getElementById("notes-list");
  ul.innerHTML = "";
  const items = DATA.meta.notes || [];
  items.forEach(t => { const li = document.createElement("li"); li.textContent = t; ul.appendChild(li); });

  document.getElementById("param-line").textContent = DATA.meta.paramLine;
  document.getElementById("page-title").textContent = DATA.meta.title;
  document.title = DATA.meta.docTitle || DATA.meta.title;
  document.getElementById("variants-title").textContent = DATA.meta.variantsTitle;
  document.getElementById("variants-hint").textContent = DATA.meta.variantsHint;
  document.getElementById("variants-caption").textContent = DATA.meta.variantsCaption;
  document.getElementById("fee-hint").textContent = DATA.meta.feeHint;
  document.getElementById("fee-caption").textContent = DATA.meta.feeCaption;
  document.getElementById("dist-caption").textContent = DATA.meta.distCaption;
}

function render(){
  const s = DATA.main, p = s.params, rounds = DATA.rounds;
  fillKpis(s);
  fillTables(s, rounds);
  fillNotes(s, p);

  // equity curve
  const curve = s.equity_curve;
  const pts = curve.map(([d, v]) => [d, v]);
  // find max drawdown index
  let peak = -Infinity, peakIdx = 0, maxDD = 0, ddEnd = -1;
  curve.forEach(([d, v], i) => {
    if (v > peak) { peak = v; peakIdx = i; }
    if (peak - v > maxDD) { maxDD = peak - v; ddEnd = i; }
  });
  lineChart(document.getElementById("chart-equity"), pts,
            {color: "var(--accent)", fill: "var(--accent)", markIdx: ddEnd, maxDD});
  document.getElementById("cap-equity").textContent =
    `${curve[0][0]} 至 ${curve[curve.length - 1][0]}，累计 ${fmt(curve[curve.length - 1][1])} 元；` +
    `最大回撤 ${fmt(maxDD)} 元（${ddEnd >= 0 ? curve[ddEnd][0] : "–"} 落底）。明细见"交易明细"与每日盈亏 CSV。`;

  // daily pnl
  const daily = DATA.daily.map(([d, v]) => [d, v]);
  barChart(document.getElementById("chart-daily"), daily, {w: 960, h: 280});
  document.getElementById("cap-daily").textContent =
    `共 ${s.daily.days} 个交易日：日均 ${fmt(s.daily.avg)} 元，标准差 ${fmt(s.daily.std)} 元，` +
    `最好 ${fmt(s.daily.best)} 元，最差 ${fmt(s.daily.worst)} 元，收涨日占比 ${pct(s.daily.positive_ratio)}。`;

  // yearly
  const years = Object.entries(s.yearly).map(([y, v]) => [y, v.pnl]);
  barChart(document.getElementById("chart-yearly"), years, {w: 480, h: 280, maxBar: 30});

  // distribution
  histChart(document.getElementById("chart-dist"), rounds.map(r => r.pnl_yuan));

  document.getElementById("link-rounds").href = DATA.files.rounds;
  document.getElementById("link-daily").href = DATA.files.daily;
}
render();
</script>
</body>
</html>
"""


SLIM_KEYS = ("params", "rounds", "total_pnl", "total_fee", "gross_pnl", "avg_pnl", "win_rate",
             "avg_win", "avg_loss", "profit_loss_ratio", "profit_factor", "max_drawdown",
             "best_round", "worst_round", "avg_return_on_risk", "stale_entry_rounds",
             "stale_exit_rounds", "truncated_rounds", "yearly", "daily")


def slim(s):
    d = {k: s[k] for k in SLIM_KEYS if k in s}
    if "daily" in d:                       # 只保留统计字段, 不带 equity_curve
        d["daily"] = {k: v for k, v in s["daily"].items() if k != "equity_curve"}
    return d


def load(tag):
    with open(os.path.join(OUT, f"{tag}_summary.json"), encoding="utf-8") as f:
        d = json.load(f)
    return d["summary"], d["rounds"], d["daily"]


def hold_notes(s, p):
    off = sum(1 for r in s.get("_rounds", []) if r.get("width_off_grid"))
    return [
        f"策略：每轮在当日收盘价上卖出 ATM 认沽、买入行权价低 0.1 元的认沽，各 1 张，"
        f"持有 {p['hold_days']} {'个交易日' if p['hold_basis'] == 'trading' else '个自然日'} 后按收盘价平仓，"
        f"随后立即按同一规则开下一轮。",
        "选约：在开仓日已挂牌、且在计划平仓日之后才到期的合约中，取最近的一个到期月；ATM = 行权价最接近当日 510050 收盘价的档位（分红调整过的合约用当日实际生效的行权价）。",
        "自然日口径下，持有期末遇周末/节假日会顺延到之后第一个交易日，实际持有 30~38 天。",
        "全部使用收盘价成交：开仓权利金 = 卖腿收盘 − 买腿收盘，平仓成本同理；未计滑点与冲击成本。",
        "基准结果未扣手续费；50ETF 期权通常按 2~5 元/张/边收费，每轮 4 笔，见「手续费敏感性」表。",
        "按 1 张 = 10,000 份计算盈亏；分红调整过的合约（A 后缀）两条腿分别按「初始行权价/调整后行权价」复原合约单位。",
        f"网格例外：ATM 下方 0.1 元档位未挂牌时取最近更低档（本次 {off} 例，明细中标「非0.1档」）。",
        "不设初始资金、不计保证金占用，故「总盈亏」是每张价差的累计金额，不是收益率；「收益/风险」以价差宽度减权利金作为每轮最大亏损。",
        f"若平仓日某腿无成交，用最近 10 个交易日内的收盘价替代（本次：开仓 {s['stale_entry_rounds']} 笔、平仓 {s['stale_exit_rounds']} 笔）。",
        "风险提示：历史收盘价上的静态回测，ATM 认沽价差在急跌行情中会快速逼近最大亏损；实盘还受流动性、保证金与跳空影响。",
    ]


def expiry_notes(s, p):
    off = sum(1 for r in s.get("_rounds", []) if r.get("width_off_grid"))
    devs = [r["trade_dev"] for r in s.get("_rounds", [])
            if r.get("trade_dev") is not None and r.get("truncated") == 0]
    dev_n = sum(1 for d in devs if d > 0.002)
    dev_max = max(devs) if devs else 0.0
    n_rounds = len(devs)
    return [
        "策略：每轮在当日收盘价卖出 ATM 认沽、买入行权价低 0.1 元的认沽，各 1 张，"
        "选择最近到期的合约并持有到到期日，按结算价（内在价值）了结，当日收盘立即开下一轮。",
        "选约：开仓日取「到期日严格晚于开仓日」的最近一个月；ATM = 行权价最接近当日 510050 收盘价的档位"
        "（分红调整过的合约用当日实际生效的行权价）。",
        "到期了结：实值期权按内在价值自动行权、虚值作废，所以用到期日 510050 收盘价算内在价值，"
        f"而不是当日期权的最后成交价——临近到期最后成交价经常偏离内在价值（本区间 {dev_n}/{n_rounds} 轮偏差 > 0.002 元，最大 {dev_max:.3f} 元）。",
        "全部使用收盘价：开仓权利金 = 卖腿收盘 − 买腿收盘；未计滑点与冲击成本。",
        "手续费：本策略每轮开仓 2 笔，到期交割不产生平仓交易费；基准未扣费，2/5 元每张的影响见下表。",
        "按 1 张 = 10,000 份计算盈亏；分红调整过的合约两条腿分别按「初始行权价/调整后行权价」复原合约单位，"
        "到期内在价值也用调整后的行权价。",
        f"网格例外：ATM 下方 0.1 元档位未挂牌时取最近更低档（本次 {off} 例）。",
        "不设初始资金、不计保证金占用，故「总盈亏」是每张价差的累计金额，不是收益率；「收益/风险」以价差宽度减权利金作为每轮最大亏损。",
        f"区间末尾若新开仓的合约尚未到期，按区间最后一交易日收盘价强制平仓（本次截断 {s['truncated_rounds']} 轮）。",
        "风险提示：历史收盘价上的静态回测，卖 ATM 认沽价差在单边下跌中会快速逼近最大亏损；实盘还受流动性、保证金与跳空影响。",
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main-tag", default=MAIN_TAG)
    ap.add_argument("--out", default="backtest_report.html")
    ap.add_argument("--mode", choices=["hold", "expiry"], default="hold")
    args = ap.parse_args()

    s, rounds, daily = load(args.main_tag)
    s = dict(s)
    s["_rounds"] = rounds
    prefix = re.sub(r"(_\d+d_(calendar|trading))?$", "", args.main_tag)
    p = s["params"]

    if args.mode == "expiry":
        variants = [dict(slim(s), label="持有到期（本策略）")]
        for tag, label in [("bt_2015-03-02_2026-11-27_30d_calendar", "固定持有 30 天（对照）"),
                           ("bt_2015-03-02_2026-11-27_30_trading", "固定持有 30 个交易日（对照）")]:
            try:
                vs, _, _ = load(tag)
                variants.append(dict(slim(vs), label=label))
            except FileNotFoundError:
                pass
        meta = {
            "title": "510050 上证50ETF · 认沽牛市价差 · 持有到期回测",
            "docTitle": "510050 认沽牛市价差 · 持有到期回测",
            "paramLine": f"区间 {p['start']} ~ {p['end']}　·　持有到到期日　·　价差宽度 {p['width']} 元　·　1 张/腿　·　收盘价开仓 / 到期内在价值结算",
            "variantsTitle": "策略对比",
            "variantsHint": "同一选约规则，只换平仓方式",
            "variantsCaption": "持有到期 vs 固定持有 30 天（自然日 / 交易日）",
            "feeHint": "每轮开仓 2 笔 + 到期交割（无平仓交易费）",
            "feeCaption": "按每张每边 X 元计费，对本策略的影响",
            "distCaption": "每轮持有到期的盈亏分布，右侧为盈利、左侧为亏损。",
            "notes": expiry_notes(s, p),
            "highlightFirst": False,
        }
    else:
        variants = []
        seen = set()
        for path in sorted(glob.glob(os.path.join(OUT, f"{prefix}_*_summary.json"))):
            tag = os.path.basename(path).replace("_summary.json", "")
            if "_fee" in tag:
                continue
            vs, _, _ = load(tag)
            key = (vs["params"]["hold_days"], vs["params"]["hold_basis"])
            if key in seen and tag != args.main_tag:
                continue
            seen.add(key)
            basis_cn = "交易日" if vs["params"]["hold_basis"] == "trading" else "自然日"
            label = f"{vs['params']['hold_days']} 天（{basis_cn}）"
            if tag == args.main_tag:
                label += " · 基准"
            variants.append((vs["params"]["hold_basis"] != "calendar", vs["params"]["hold_days"],
                             dict(slim(vs), label=label)))
        variants.sort(key=lambda x: (x[0], x[1]))
        variants = [v for _, _, v in variants]
        meta = {
            "title": "510050 上证50ETF · 认沽期权牛市价差 · 滚动回测",
            "docTitle": "510050 认沽牛市价差 · 30 天滚动回测",
            "paramLine": f"区间 {p['start']} ~ {p['end']}　·　持有 {p['hold_days']} "
                         f"{'个交易日' if p['hold_basis'] == 'trading' else '个自然日'}　·　"
                         f"价差宽度 {p['width']} 元　·　1 张/腿　·　收盘价成交",
            "variantsTitle": "参数敏感性",
            "variantsHint": "同样的规则，只改持有期",
            "variantsCaption": "持有期 15/20/30/45/60 天的对比（30 天另给「交易日」口径）",
            "feeHint": "每轮 4 笔成交（开仓/平仓 × 两条腿）",
            "feeCaption": "按每张每边 X 元计费，对 30 天基准策略的影响",
            "distCaption": "每轮持有 30 天后的盈亏分布，右侧为盈利、左侧为亏损。",
            "notes": hold_notes(s, p),
            "highlightFirst": False,
        }

    fee_variants = [dict(slim({**s, "params": {**p, "fee": 0.0}}), label="买入/卖出各一次，无手续费")]
    for path in sorted(glob.glob(os.path.join(OUT, f"{prefix}_fee*_summary.json"))):
        tag = os.path.basename(path).replace("_summary.json", "")
        vs, _, _ = load(tag)
        fee_variants.append(slim(vs))

    payload = {
        "main": {k: v for k, v in s.items() if k != "_rounds"},
        "rounds": rounds,
        "daily": [[d, v] for d, v in sorted(daily.items())],
        "variants": variants,
        "feeVariants": fee_variants,
        "meta": meta,
        "files": {
            "rounds": f"{args.main_tag}_rounds.csv",
            "daily": f"{args.main_tag}_daily.csv",
        },
    }
    payload["main"]["params"] = p
    html = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(OUT, args.out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, f"{len(html)/1024:.0f} KB")


if __name__ == "__main__":
    main()
