
import pandas as pd
import sqlite3
from pathlib import Path
from sqlalchemy import create_engine, text

PROCESSED = Path("data/processed")
DB_PATH = "bluestock_mf.db"

engine = create_engine(f"sqlite:///{DB_PATH}")

def read(name):
    return pd.read_csv(PROCESSED / name)

# Read cleaned datasets
funds = read("01_fund_master.csv")
nav = read("02_nav_history.csv")
aum = read("03_aum_by_fund_house.csv")
sip = read("04_monthly_sip_inflows.csv")
category = read("05_category_inflows.csv")
folios = read("06_industry_folio_count.csv")
performance = read("07_scheme_performance.csv")
transactions = read("08_investor_transactions.csv")
holdings = read("09_portfolio_holdings.csv")
benchmarks = read("10_benchmark_indices.csv")

# Normalize date values
date_columns = {
    "nav": "date",
    "aum": "date",
    "transactions": "transaction_date"
}

nav["date"] = pd.to_datetime(nav["date"])
aum["date"] = pd.to_datetime(aum["date"])
transactions["transaction_date"] = pd.to_datetime(
    transactions["transaction_date"]
)

# Build date dimension from all relevant dates
all_dates = pd.concat([
    nav["date"],
    aum["date"],
    transactions["transaction_date"]
]).dropna().drop_duplicates().sort_values()

dim_date = pd.DataFrame({"full_date": all_dates.dt.strftime("%Y-%m-%d")})
dim_date["date_key"] = pd.to_datetime(
    dim_date["full_date"]
).dt.strftime("%Y%m%d").astype(int)
dim_date["year"] = pd.to_datetime(dim_date["full_date"]).dt.year
dim_date["quarter"] = pd.to_datetime(dim_date["full_date"]).dt.quarter
dim_date["month"] = pd.to_datetime(dim_date["full_date"]).dt.month
dim_date["month_name"] = pd.to_datetime(
    dim_date["full_date"]
).dt.month_name()
dim_date["day"] = pd.to_datetime(dim_date["full_date"]).dt.day

date_lookup = dict(zip(dim_date["full_date"], dim_date["date_key"]))

# Prepare NAV fact
nav["date_key"] = nav["date"].dt.strftime("%Y-%m-%d").map(date_lookup)
fact_nav = nav[["amfi_code", "date_key", "nav"]].copy()

# Prepare AUM fact
aum["date_key"] = aum["date"].dt.strftime("%Y-%m-%d").map(date_lookup)
fact_aum = aum[[
    "fund_house", "date_key", "aum_lakh_crore",
    "aum_crore", "num_schemes"
]].copy()

# Prepare transaction fact
transactions["date_key"] = (
    transactions["transaction_date"]
    .dt.strftime("%Y-%m-%d").map(date_lookup)
)

fact_transactions = transactions[[
    "investor_id", "amfi_code", "date_key", "transaction_type",
    "amount_inr", "state", "city", "city_tier", "age_group",
    "gender", "annual_income_lakh", "payment_mode", "kyc_status"
]].copy()

# Prepare performance fact
fact_performance = performance[[
    "amfi_code", "return_1yr_pct", "return_3yr_pct",
    "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
    "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
    "max_drawdown_pct", "aum_crore", "expense_ratio_pct",
    "morningstar_rating", "risk_grade", "return_anomaly",
    "expense_ratio_flag"
]].copy()

# Load schema
schema = Path("schema.sql").read_text(encoding="utf-8")

with engine.begin() as connection:
    for statement in schema.split(";"):
        if statement.strip():
            connection.execute(text(statement))

# Load dimension tables first
funds.to_sql("dim_fund", engine, if_exists="append", index=False)
dim_date.to_sql("dim_date", engine, if_exists="append", index=False)

# Load fact tables
fact_nav.to_sql("fact_nav", engine, if_exists="append", index=False)
fact_transactions.to_sql(
    "fact_transactions", engine, if_exists="append", index=False
)
fact_performance.to_sql(
    "fact_performance", engine, if_exists="append", index=False
)
fact_aum.to_sql("fact_aum", engine, if_exists="append", index=False)

# Load remaining cleaned datasets as additional tables
extra_datasets = {
    "monthly_sip_inflows": sip,
    "category_inflows": category,
    "industry_folio_count": folios,
    "portfolio_holdings": holdings,
    "benchmark_indices": benchmarks
}

for table_name, dataframe in extra_datasets.items():
    dataframe.to_sql(table_name, engine, if_exists="replace", index=False)

# Verify row counts
tables = [
    "dim_fund", "dim_date", "fact_nav", "fact_transactions",
    "fact_performance", "fact_aum", "monthly_sip_inflows",
    "category_inflows", "industry_folio_count",
    "portfolio_holdings", "benchmark_indices"
]

print("\nDATABASE LOAD REPORT")
print("-" * 45)

with engine.connect() as connection:
    for table in tables:
        count = connection.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar()
        print(f"{table}: {count:,} rows")

print("\nSQLite database created:", DB_PATH)
engine.dispose()
