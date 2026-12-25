
import pandas as pd
from pathlib import Path

RAW = Path("data/raw")
PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)

def load(name):
    return pd.read_csv(RAW / name)

def save(df, name):
    df.to_csv(PROCESSED / name, index=False)
    print(f"{name}: {len(df):,} rows saved")

# 1. FUND MASTER
df = load("01_fund_master.csv")
df["amfi_code"] = df["amfi_code"].astype("string")
df["launch_date"] = pd.to_datetime(df["launch_date"], errors="coerce")

for col in ["expense_ratio_pct", "exit_load_pct",
            "min_sip_amount", "min_lumpsum_amount"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.drop_duplicates(subset=["amfi_code"])
save(df, "01_fund_master.csv")

# 2. NAV HISTORY
df = load("02_nav_history.csv")
df["amfi_code"] = df["amfi_code"].astype("string")
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

df = df.dropna(subset=["amfi_code", "date"])
df = df.sort_values(["amfi_code", "date"])
df = df.drop_duplicates(subset=["amfi_code", "date"], keep="last")

# Fill missing NAV only on existing dates within each fund.
df["nav"] = df.groupby("amfi_code")["nav"].ffill()

# Reject invalid NAV values.
df = df[df["nav"].notna() & (df["nav"] > 0)]
save(df, "02_nav_history.csv")

# 3. AUM BY FUND HOUSE
df = load("03_aum_by_fund_house.csv")
df["date"] = pd.to_datetime(df["date"], errors="coerce")

for col in ["aum_lakh_crore", "aum_crore", "num_schemes"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["date", "fund_house"])
df = df.drop_duplicates()
save(df, "03_aum_by_fund_house.csv")

# 4. MONTHLY SIP INFLOWS
df = load("04_monthly_sip_inflows.csv")
df["month"] = pd.to_datetime(df["month"], errors="coerce")

for col in df.columns:
    if col != "month":
        df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["month"]).drop_duplicates(subset=["month"])
save(df, "04_monthly_sip_inflows.csv")

# 5. CATEGORY INFLOWS
df = load("05_category_inflows.csv")
df["month"] = pd.to_datetime(df["month"], errors="coerce")
df["net_inflow_crore"] = pd.to_numeric(
    df["net_inflow_crore"], errors="coerce"
)
df = df.dropna(subset=["month", "category"])
df = df.drop_duplicates()
save(df, "05_category_inflows.csv")

# 6. INDUSTRY FOLIO COUNT
df = load("06_industry_folio_count.csv")
df["month"] = pd.to_datetime(df["month"], errors="coerce")

for col in df.columns:
    if col != "month":
        df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["month"]).drop_duplicates(subset=["month"])
save(df, "06_industry_folio_count.csv")

# 7. SCHEME PERFORMANCE
df = load("07_scheme_performance.csv")
df["amfi_code"] = df["amfi_code"].astype("string")

performance_cols = [
    "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
    "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio",
    "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct",
    "aum_crore", "expense_ratio_pct", "morningstar_rating"
]

for col in performance_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")

return_cols = [
    "return_1yr_pct", "return_3yr_pct", "return_5yr_pct"
]

df["return_anomaly"] = df[return_cols].abs().gt(100).any(axis=1)
df["expense_ratio_flag"] = ~df["expense_ratio_pct"].between(
    0.1, 2.5, inclusive="both"
)

df = df.drop_duplicates(subset=["amfi_code"])
save(df, "07_scheme_performance.csv")

# 8. INVESTOR TRANSACTIONS
df = load("08_investor_transactions.csv")
df["transaction_date"] = pd.to_datetime(
    df["transaction_date"], errors="coerce"
)
df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
df["amfi_code"] = df["amfi_code"].astype("string")

# Standardize transaction types.
type_map = {
    "sip": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "lump-sum": "Lumpsum",
    "redemption": "Redemption"
}

df["transaction_type"] = (
    df["transaction_type"].astype("string").str.strip().str.lower()
    .map(type_map).fillna(df["transaction_type"].astype("string").str.strip())
)

# Standardize KYC formatting and flag unexpected values.
df["kyc_status"] = (
    df["kyc_status"].astype("string").str.strip().str.title()
)
valid_kyc = {"Verified", "Pending", "Rejected"}
df["kyc_status_valid"] = df["kyc_status"].isin(valid_kyc)

# Keep only valid dates and positive transaction amounts.
df = df.dropna(subset=["transaction_date", "amount_inr"])
df = df[df["amount_inr"] > 0]
df = df.drop_duplicates()

save(df, "08_investor_transactions.csv")

# 9. PORTFOLIO HOLDINGS
df = load("09_portfolio_holdings.csv")
df["amfi_code"] = df["amfi_code"].astype("string")
df["portfolio_date"] = pd.to_datetime(
    df["portfolio_date"], errors="coerce"
)

for col in ["weight_pct", "market_value_cr", "current_price_inr"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["amfi_code", "portfolio_date"])
df = df.drop_duplicates()
save(df, "09_portfolio_holdings.csv")

# 10. BENCHMARK INDICES
df = load("10_benchmark_indices.csv")
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["close_value"] = pd.to_numeric(
    df["close_value"], errors="coerce"
)

df = df.dropna(subset=["date", "index_name", "close_value"])
df = df[df["close_value"] > 0]
df = df.drop_duplicates(subset=["date", "index_name"])
save(df, "10_benchmark_indices.csv")

print("\nDay 2 cleaning completed!")
print("All 10 cleaned CSV files are in data/processed/")
