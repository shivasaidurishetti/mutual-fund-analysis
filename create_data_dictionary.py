
import pandas as pd
from pathlib import Path

folder = Path("data/processed")

definitions = {
    "amfi_code": "AMFI unique mutual fund scheme identifier.",
    "fund_house": "Asset management company managing the scheme.",
    "scheme_name": "Name of the mutual fund scheme.",
    "category": "Broad mutual fund investment category.",
    "sub_category": "Specific investment classification.",
    "plan": "Regular or Direct investment plan.",
    "launch_date": "Date the scheme was launched.",
    "benchmark": "Market index used to compare scheme performance.",
    "expense_ratio_pct": "Annual fund expenses as a percentage of assets.",
    "exit_load_pct": "Fee charged on eligible early withdrawals.",
    "nav": "Net Asset Value per mutual fund unit.",
    "date": "Observation or reporting date.",
    "aum_crore": "Assets under management measured in crore rupees.",
    "aum_lakh_crore": "Assets under management measured in lakh crore rupees.",
    "num_schemes": "Number of schemes managed by the fund house.",
    "transaction_type": "Investor transaction classification.",
    "amount_inr": "Transaction amount in Indian rupees.",
    "kyc_status": "Know Your Customer verification status.",
    "return_1yr_pct": "Scheme return over one year, in percentage.",
    "return_3yr_pct": "Scheme return over three years, in percentage.",
    "return_5yr_pct": "Scheme return over five years, in percentage.",
    "benchmark_3yr_pct": "Benchmark return over three years, in percentage.",
    "alpha": "Risk-adjusted excess return measure.",
    "beta": "Measure of sensitivity to market movements.",
    "sharpe_ratio": "Risk-adjusted return relative to total volatility.",
    "sortino_ratio": "Risk-adjusted return relative to downside volatility.",
    "std_dev_ann_pct": "Annualized standard deviation of returns.",
    "max_drawdown_pct": "Largest peak-to-trough decline, in percentage.",
    "weight_pct": "Holding's percentage weight in the portfolio.",
    "market_value_cr": "Market value of a holding in crore rupees.",
    "current_price_inr": "Current holding price in Indian rupees.",
    "close_value": "Closing value of a benchmark index.",
    "index_name": "Name of the benchmark market index.",
    "month": "Reporting month.",
    "net_inflow_crore": "Net category investment inflow in crore rupees.",
    "sip_inflow_crore": "Monthly systematic investment plan inflow.",
    "yoy_growth_pct": "Year-over-year growth rate in percentage.",
    "total_folios_crore": "Total investor folios in crore.",
    "return_anomaly": "Flag indicating unusually large return values.",
    "expense_ratio_flag": "Flag indicating expense ratio outside 0.1%-2.5%.",
    "kyc_status_valid": "Flag indicating whether KYC status is recognized."
}

files = sorted(folder.glob("*.csv"))

with open("data_dictionary.md", "w", encoding="utf-8") as f:
    f.write("# Bluestock Mutual Fund Analysis - Data Dictionary\n\n")
    f.write("## Project overview\n\n")
    f.write(
        "This document describes the ten cleaned datasets used in the "
        "Bluestock Mutual Fund Analysis project. Data types are inferred "
        "from the cleaned CSV files using pandas. Monetary values retain "
        "the units indicated in their column names.\n\n"
    )

    f.write("## Source and cleaning notes\n\n")
    f.write("- Source: Company-provided capstone CSV datasets.\n")
    f.write("- Cleaned files: `data/processed/`.\n")
    f.write("- Original files: `data/raw/`.\n")
    f.write("- Date fields are parsed and standardized where applicable.\n")
    f.write("- Duplicate records and invalid values are handled by the "
            "cleaning script.\n\n")

    for file in files:
        df = pd.read_csv(file, nrows=5)
        f.write(f"## {file.name}\n\n")
        f.write(f"Source file: `data/raw/{file.name}`\n\n")
        f.write("| Column | Data type | Business definition |\n")
        f.write("|---|---|---|\n")

        for col in df.columns:
            dtype = str(df[col].dtype)
            definition = definitions.get(
                col,
                f"{col.replace('_', ' ').capitalize()} "
                "recorded in the source dataset."
            )
            f.write(f"| `{col}` | `{dtype}` | {definition} |\n")

        f.write("\n")

    f.write("## Database references\n\n")
    f.write("- `dim_fund`: Fund master dimension.\n")
    f.write("- `dim_date`: Calendar date dimension.\n")
    f.write("- `fact_nav`: Historical scheme NAV.\n")
    f.write("- `fact_transactions`: Investor transactions.\n")
    f.write("- `fact_performance`: Scheme performance metrics.\n")
    f.write("- `fact_aum`: Fund-house AUM observations.\n")
    f.write("- Additional source datasets are loaded as separate tables.\n")

print("data_dictionary.md created successfully.")
