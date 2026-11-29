-- 510050_options.sqlite 常用查询示例

-- 1) 前复权收盘价 (总收益口径, 回测用)
SELECT trade_date, close, close_qfq, close_hfq, adj_factor
FROM etf_daily ORDER BY trade_date;

-- 2) 分红/拆分事件
SELECT event_date, event_type, record_date, cash_per_share, split_ratio, status
FROM etf_dividend ORDER BY event_date;

-- 3) 某到期月的全部合约 (T型报价两侧)
SELECT security_id, symbol, side, strike, list_date, expiry_date, is_adjusted
FROM option_contract WHERE expiry_month = '2024-06' ORDER BY strike, side;

-- 4) 某交易日全市场期权收盘价
SELECT c.expiry_month, c.side, c.strike, d.close, d.volume
FROM option_daily d JOIN option_contract c ON c.security_id = d.security_id
WHERE d.trade_date = '2024-06-21'
ORDER BY c.expiry_month, c.strike, c.side;

-- 5) 单个合约的完整历史
SELECT * FROM option_daily WHERE security_id = '10000001' ORDER BY trade_date;

-- 6) 分红调整过的合约 (行权价发生变化)
SELECT security_id, symbol_initial, symbol, strike, strike_after_adjust, adjust_date, expiry_date
FROM option_contract WHERE is_adjusted = 1 ORDER BY adjust_date DESC LIMIT 20;

-- 7) 当前挂牌合约
SELECT security_id, symbol, side, strike, expiry_date, last_bar_date
FROM option_contract
WHERE list_date <= '2026-11-27' AND expiry_date >= '2026-11-27'
ORDER BY expiry_date, strike, side;

-- 8) 每月成交覆盖度
SELECT substr(trade_date,1,7) AS month, COUNT(DISTINCT security_id) AS contracts, COUNT(*) AS bars
FROM option_daily GROUP BY 1 ORDER BY 1;

-- 9) 近月合约每日成交量 (流动性概览)
SELECT d.trade_date, SUM(d.volume) AS total_volume, COUNT(*) AS contracts
FROM option_daily d JOIN option_contract c ON c.security_id = d.security_id
WHERE c.expiry_month = substr(d.trade_date,1,7)
GROUP BY 1 ORDER BY 1 DESC LIMIT 30;
