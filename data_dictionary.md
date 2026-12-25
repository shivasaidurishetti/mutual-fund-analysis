# Bluestock Mutual Fund Analysis - Data Dictionary

## Project overview

This document describes the ten cleaned datasets used in the Bluestock Mutual Fund Analysis project. Data types are inferred from the cleaned CSV files using pandas. Monetary values retain the units indicated in their column names.

## Source and cleaning notes

- Source: Company-provided capstone CSV datasets.
- Cleaned files: `data/processed/`.
- Original files: `data/raw/`.
- Date fields are parsed and standardized where applicable.
- Duplicate records and invalid values are handled by the cleaning script.

## 01_fund_master.csv

Source file: `data/raw/01_fund_master.csv`

| Column | Data type | Business definition |
|---|---|---|
| `amfi_code` | `int64` | AMFI unique mutual fund scheme identifier. |
| `fund_house` | `str` | Asset management company managing the scheme. |
| `scheme_name` | `str` | Name of the mutual fund scheme. |
| `category` | `str` | Broad mutual fund investment category. |
| `sub_category` | `str` | Specific investment classification. |
| `plan` | `str` | Regular or Direct investment plan. |
| `launch_date` | `str` | Date the scheme was launched. |
| `benchmark` | `str` | Market index used to compare scheme performance. |
| `expense_ratio_pct` | `float64` | Annual fund expenses as a percentage of assets. |
| `exit_load_pct` | `float64` | Fee charged on eligible early withdrawals. |
| `min_sip_amount` | `int64` | Min sip amount recorded in the source dataset. |
| `min_lumpsum_amount` | `int64` | Min lumpsum amount recorded in the source dataset. |
| `fund_manager` | `str` | Fund manager recorded in the source dataset. |
| `risk_category` | `str` | Risk category recorded in the source dataset. |
| `sebi_category_code` | `str` | Sebi category code recorded in the source dataset. |

## 02_nav_history.csv

Source file: `data/raw/02_nav_history.csv`

| Column | Data type | Business definition |
|---|---|---|
| `amfi_code` | `int64` | AMFI unique mutual fund scheme identifier. |
| `date` | `str` | Observation or reporting date. |
| `nav` | `float64` | Net Asset Value per mutual fund unit. |

## 03_aum_by_fund_house.csv

Source file: `data/raw/03_aum_by_fund_house.csv`

| Column | Data type | Business definition |
|---|---|---|
| `date` | `str` | Observation or reporting date. |
| `fund_house` | `str` | Asset management company managing the scheme. |
| `aum_lakh_crore` | `float64` | Assets under management measured in lakh crore rupees. |
| `aum_crore` | `int64` | Assets under management measured in crore rupees. |
| `num_schemes` | `int64` | Number of schemes managed by the fund house. |

## 04_monthly_sip_inflows.csv

Source file: `data/raw/04_monthly_sip_inflows.csv`

| Column | Data type | Business definition |
|---|---|---|
| `month` | `str` | Reporting month. |
| `sip_inflow_crore` | `int64` | Monthly systematic investment plan inflow. |
| `active_sip_accounts_crore` | `float64` | Active sip accounts crore recorded in the source dataset. |
| `new_sip_accounts_lakh` | `float64` | New sip accounts lakh recorded in the source dataset. |
| `sip_aum_lakh_crore` | `float64` | Sip aum lakh crore recorded in the source dataset. |
| `yoy_growth_pct` | `float64` | Year-over-year growth rate in percentage. |

## 05_category_inflows.csv

Source file: `data/raw/05_category_inflows.csv`

| Column | Data type | Business definition |
|---|---|---|
| `month` | `str` | Reporting month. |
| `category` | `str` | Broad mutual fund investment category. |
| `net_inflow_crore` | `float64` | Net category investment inflow in crore rupees. |

## 06_industry_folio_count.csv

Source file: `data/raw/06_industry_folio_count.csv`

| Column | Data type | Business definition |
|---|---|---|
| `month` | `str` | Reporting month. |
| `total_folios_crore` | `float64` | Total investor folios in crore. |
| `equity_folios_crore` | `float64` | Equity folios crore recorded in the source dataset. |
| `debt_folios_crore` | `float64` | Debt folios crore recorded in the source dataset. |
| `hybrid_folios_crore` | `float64` | Hybrid folios crore recorded in the source dataset. |
| `others_folios_crore` | `float64` | Others folios crore recorded in the source dataset. |

## 07_scheme_performance.csv

Source file: `data/raw/07_scheme_performance.csv`

| Column | Data type | Business definition |
|---|---|---|
| `amfi_code` | `int64` | AMFI unique mutual fund scheme identifier. |
| `scheme_name` | `str` | Name of the mutual fund scheme. |
| `fund_house` | `str` | Asset management company managing the scheme. |
| `category` | `str` | Broad mutual fund investment category. |
| `plan` | `str` | Regular or Direct investment plan. |
| `return_1yr_pct` | `float64` | Scheme return over one year, in percentage. |
| `return_3yr_pct` | `float64` | Scheme return over three years, in percentage. |
| `return_5yr_pct` | `float64` | Scheme return over five years, in percentage. |
| `benchmark_3yr_pct` | `float64` | Benchmark return over three years, in percentage. |
| `alpha` | `float64` | Risk-adjusted excess return measure. |
| `beta` | `float64` | Measure of sensitivity to market movements. |
| `sharpe_ratio` | `float64` | Risk-adjusted return relative to total volatility. |
| `sortino_ratio` | `float64` | Risk-adjusted return relative to downside volatility. |
| `std_dev_ann_pct` | `float64` | Annualized standard deviation of returns. |
| `max_drawdown_pct` | `float64` | Largest peak-to-trough decline, in percentage. |
| `aum_crore` | `int64` | Assets under management measured in crore rupees. |
| `expense_ratio_pct` | `float64` | Annual fund expenses as a percentage of assets. |
| `morningstar_rating` | `int64` | Morningstar rating recorded in the source dataset. |
| `risk_grade` | `str` | Risk grade recorded in the source dataset. |
| `return_anomaly` | `bool` | Flag indicating unusually large return values. |
| `expense_ratio_flag` | `bool` | Flag indicating expense ratio outside 0.1%-2.5%. |

## 08_investor_transactions.csv

Source file: `data/raw/08_investor_transactions.csv`

| Column | Data type | Business definition |
|---|---|---|
| `investor_id` | `str` | Investor id recorded in the source dataset. |
| `transaction_date` | `str` | Transaction date recorded in the source dataset. |
| `amfi_code` | `int64` | AMFI unique mutual fund scheme identifier. |
| `transaction_type` | `str` | Investor transaction classification. |
| `amount_inr` | `int64` | Transaction amount in Indian rupees. |
| `state` | `str` | State recorded in the source dataset. |
| `city` | `str` | City recorded in the source dataset. |
| `city_tier` | `str` | City tier recorded in the source dataset. |
| `age_group` | `str` | Age group recorded in the source dataset. |
| `gender` | `str` | Gender recorded in the source dataset. |
| `annual_income_lakh` | `float64` | Annual income lakh recorded in the source dataset. |
| `payment_mode` | `str` | Payment mode recorded in the source dataset. |
| `kyc_status` | `str` | Know Your Customer verification status. |
| `kyc_status_valid` | `bool` | Flag indicating whether KYC status is recognized. |

## 09_portfolio_holdings.csv

Source file: `data/raw/09_portfolio_holdings.csv`

| Column | Data type | Business definition |
|---|---|---|
| `amfi_code` | `int64` | AMFI unique mutual fund scheme identifier. |
| `stock_symbol` | `str` | Stock symbol recorded in the source dataset. |
| `stock_name` | `str` | Stock name recorded in the source dataset. |
| `sector` | `str` | Sector recorded in the source dataset. |
| `weight_pct` | `float64` | Holding's percentage weight in the portfolio. |
| `market_value_cr` | `float64` | Market value of a holding in crore rupees. |
| `current_price_inr` | `float64` | Current holding price in Indian rupees. |
| `portfolio_date` | `str` | Portfolio date recorded in the source dataset. |

## 10_benchmark_indices.csv

Source file: `data/raw/10_benchmark_indices.csv`

| Column | Data type | Business definition |
|---|---|---|
| `date` | `str` | Observation or reporting date. |
| `index_name` | `str` | Name of the benchmark market index. |
| `close_value` | `float64` | Closing value of a benchmark index. |

## Database references

- `dim_fund`: Fund master dimension.
- `dim_date`: Calendar date dimension.
- `fact_nav`: Historical scheme NAV.
- `fact_transactions`: Investor transactions.
- `fact_performance`: Scheme performance metrics.
- `fact_aum`: Fund-house AUM observations.
- Additional source datasets are loaded as separate tables.
