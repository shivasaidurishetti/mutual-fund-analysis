
-- 1. Top 5 fund houses by latest AUM
SELECT fund_house, aum_crore, full_date
FROM (
    SELECT a.fund_house, a.aum_crore, d.full_date,
           ROW_NUMBER() OVER (
               PARTITION BY a.fund_house
               ORDER BY d.full_date DESC
           ) AS rn
    FROM fact_aum a
    JOIN dim_date d ON a.date_key = d.date_key
)
WHERE rn = 1
ORDER BY aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT d.year, d.month,
       ROUND(AVG(n.nav), 4) AS average_nav
FROM fact_nav n
JOIN dim_date d ON n.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- 3. SIP inflow year-over-year growth
SELECT month, sip_inflow_crore, yoy_growth_pct
FROM monthly_sip_inflows
ORDER BY month;

-- 4. Transactions by state
SELECT state, COUNT(*) AS transaction_count,
       ROUND(SUM(amount_inr), 2) AS total_amount
FROM fact_transactions
GROUP BY state
ORDER BY transaction_count DESC;

-- 5. Funds with expense ratio below 1%
SELECT amfi_code, scheme_name, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct;

-- 6. Top 10 funds by 3-year returns
SELECT f.scheme_name, p.return_3yr_pct
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
ORDER BY p.return_3yr_pct DESC
LIMIT 10;

-- 7. Transaction amount by transaction type
SELECT transaction_type,
       COUNT(*) AS total_transactions,
       ROUND(SUM(amount_inr), 2) AS total_amount
FROM fact_transactions
GROUP BY transaction_type
ORDER BY total_amount DESC;

-- 8. Portfolio allocation by sector
SELECT sector,
       ROUND(SUM(weight_pct), 2) AS total_weight_pct,
       ROUND(SUM(market_value_cr), 2) AS market_value_cr
FROM portfolio_holdings
GROUP BY sector
ORDER BY market_value_cr DESC;

-- 9. Average scheme performance by category
SELECT f.category,
       ROUND(AVG(p.return_1yr_pct), 2) AS avg_1yr_return,
       ROUND(AVG(p.return_3yr_pct), 2) AS avg_3yr_return,
       ROUND(AVG(p.return_5yr_pct), 2) AS avg_5yr_return
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
GROUP BY f.category
ORDER BY avg_3yr_return DESC;

-- 10. KYC status distribution
SELECT kyc_status,
       COUNT(*) AS transaction_count,
       ROUND(100.0 * COUNT(*) /
           (SELECT COUNT(*) FROM fact_transactions), 2) AS percentage
FROM fact_transactions
GROUP BY kyc_status
ORDER BY transaction_count DESC;
