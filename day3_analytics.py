
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.stats import linregress

RAW = Path("data/raw")
PROCESSED = Path("data/processed")
PROCESSED.mkdir(exist_ok=True, parents=True)

RF = 0.065
TRADING_DAYS = 252

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------

nav = pd.read_csv(PROCESSED / "02_nav_history.csv")
funds = pd.read_csv(PROCESSED / "01_fund_master.csv")
performance = pd.read_csv(PROCESSED / "07_scheme_performance.csv")
benchmarks = pd.read_csv(PROCESSED / "10_benchmark_indices.csv")

nav["date"] = pd.to_datetime(nav["date"])
benchmarks["date"] = pd.to_datetime(benchmarks["date"])

nav["amfi_code"] = nav["amfi_code"].astype(str)
funds["amfi_code"] = funds["amfi_code"].astype(str)
performance["amfi_code"] = performance["amfi_code"].astype(str)

nav = nav.sort_values(["amfi_code", "date"])

# --------------------------------------------------
# 2. DAILY RETURNS
# --------------------------------------------------

nav["daily_return"] = (
    nav.groupby("amfi_code")["nav"].pct_change()
)

returns = nav.dropna(subset=["daily_return"]).copy()

returns.to_csv(
    PROCESSED / "daily_returns.csv", index=False
)

print("\nDAILY RETURN VALIDATION")
print(returns["daily_return"].describe())
print("Schemes:", returns["amfi_code"].nunique())
print("Missing returns:", returns["daily_return"].isna().sum())

# --------------------------------------------------
# 3. CAGR: 1 YEAR, 3 YEARS, 5 YEARS
# --------------------------------------------------

cagr_rows = []

for code, group in nav.groupby("amfi_code"):
    group = group.sort_values("date")
    end_date = group["date"].max()
    end_nav = group.loc[group["date"] == end_date, "nav"].iloc[-1]

    row = {"amfi_code": code, "end_date": end_date}

    for years in [1, 3, 5]:
        target_date = end_date - pd.DateOffset(years=years)
        eligible = group[group["date"] <= target_date]

        if len(eligible) == 0:
            row[f"cagr_{years}yr_pct"] = np.nan
            continue

        start_nav = eligible.iloc[-1]["nav"]
        actual_years = (end_date - eligible.iloc[-1]["date"]).days / 365.25

        if start_nav > 0 and actual_years > 0:
            cagr = (end_nav / start_nav) ** (1 / actual_years) - 1
            row[f"cagr_{years}yr_pct"] = cagr * 100
        else:
            row[f"cagr_{years}yr_pct"] = np.nan

    cagr_rows.append(row)

cagr = pd.DataFrame(cagr_rows)

cagr = cagr.merge(
    funds[["amfi_code", "scheme_name", "fund_house", "category"]],
    on="amfi_code", how="left"
)

cagr.to_csv(PROCESSED / "cagr_comparison.csv", index=False)

# --------------------------------------------------
# 4. SHARPE, SORTINO AND MAXIMUM DRAWDOWN
# --------------------------------------------------

daily_rf = (1 + RF) ** (1 / TRADING_DAYS) - 1

metric_rows = []

for code, group in returns.groupby("amfi_code"):
    group = group.sort_values("date")
    r = group["daily_return"].dropna()

    excess = r - daily_rf
    volatility = r.std()

    sharpe = (
        excess.mean() / volatility * np.sqrt(TRADING_DAYS)
        if volatility > 0 else np.nan
    )

    negative_returns = r[r < 0]
    downside_std = negative_returns.std()

    sortino = (
        excess.mean() / downside_std * np.sqrt(TRADING_DAYS)
        if downside_std > 0 else np.nan
    )

    prices = group.set_index("date")["nav"]
    running_max = prices.cummax()
    drawdown = prices / running_max - 1

    trough_date = drawdown.idxmin()
    max_dd = drawdown.min()
    peak_date = prices.loc[:trough_date].idxmax()
    peak_value = prices.loc[peak_date]

    recovery = prices[
        (prices.index > trough_date) &
        (prices >= peak_value)
    ]

    recovery_date = recovery.index[0] if len(recovery) else pd.NaT

    metric_rows.append({
        "amfi_code": code,
        "sharpe_ratio_calculated": sharpe,
        "sortino_ratio_calculated": sortino,
        "max_drawdown_pct": max_dd * 100,
        "drawdown_peak_date": peak_date,
        "drawdown_trough_date": trough_date,
        "recovery_date": recovery_date
    })

metrics = pd.DataFrame(metric_rows)

# --------------------------------------------------
# 5. ALPHA AND BETA USING NIFTY 100
# --------------------------------------------------

benchmarks["index_name"] = (
    benchmarks["index_name"].astype(str).str.upper().str.strip()
)

def get_index_returns(keyword):
    selected = benchmarks[
        benchmarks["index_name"].str.replace(" ", "", regex=False)
        .str.contains(keyword.replace(" ", ""), regex=False)
    ].copy()

    if selected.empty:
        raise ValueError(
            f"Benchmark {keyword} not found. Available indexes: "
            f"{sorted(benchmarks['index_name'].unique())}"
        )

    # Prefer exact normalized index name when available.
    normalized = selected["index_name"].str.replace(
        " ", "", regex=False
    )
    exact = selected[normalized == keyword.replace(" ", "")]

    if not exact.empty:
        selected = exact

    selected = selected.sort_values("date")
    selected = selected.drop_duplicates("date", keep="last")
    selected["benchmark_return"] = selected["close_value"].pct_change()

    return selected[["date", "benchmark_return"]].dropna()

nifty100 = get_index_returns("NIFTY100")
nifty50 = get_index_returns("NIFTY50")

alpha_rows = []

for code, group in returns.groupby("amfi_code"):
    aligned = group[["date", "daily_return"]].merge(
        nifty100, on="date", how="inner"
    ).dropna()

    if len(aligned) < 30:
        alpha_rows.append({
            "amfi_code": code,
            "alpha_annual_pct": np.nan,
            "beta": np.nan,
            "regression_r_squared": np.nan,
            "observations": len(aligned)
        })
        continue

    result = linregress(
        aligned["benchmark_return"],
        aligned["daily_return"]
    )

    alpha_rows.append({
        "amfi_code": code,
        "alpha_annual_pct": result.intercept * TRADING_DAYS * 100,
        "beta": result.slope,
        "regression_r_squared": result.rvalue ** 2,
        "observations": len(aligned)
    })

alpha_beta = pd.DataFrame(alpha_rows)

alpha_beta = alpha_beta.merge(
    funds[["amfi_code", "scheme_name", "fund_house"]],
    on="amfi_code", how="left"
)

alpha_beta.to_csv(
    PROCESSED / "alpha_beta.csv", index=False
)

# --------------------------------------------------
# 6. BUILD COMBINED SCORECARD
# --------------------------------------------------

scorecard = (
    funds[[
        "amfi_code", "scheme_name", "fund_house",
        "category", "expense_ratio_pct"
    ]]
    .merge(cagr, on=[
        "amfi_code", "scheme_name", "fund_house", "category"
    ], how="left")
    .merge(metrics, on="amfi_code", how="left")
    .merge(alpha_beta[[
        "amfi_code", "alpha_annual_pct", "beta",
        "regression_r_squared"
    ]], on="amfi_code", how="left")
)

# Use calculated metrics; use source 3-year returns only if
# calculated CAGR is unavailable.
scorecard["return_3yr_score_input"] = (
    scorecard["cagr_3yr_pct"]
)

rank_specs = {
    "return_rank": ("return_3yr_score_input", False),
    "sharpe_rank": ("sharpe_ratio_calculated", False),
    "alpha_rank": ("alpha_annual_pct", False),
    "expense_rank": ("expense_ratio_pct", True),
    "drawdown_rank": ("max_drawdown_pct", True)
}

for rank_col, (source_col, higher_is_better) in rank_specs.items():
    scorecard[rank_col] = scorecard[source_col].rank(
        ascending=higher_is_better, pct=True
    ) * 100

weights = {
    "return_rank": 0.30,
    "sharpe_rank": 0.25,
    "alpha_rank": 0.20,
    "expense_rank": 0.15,
    "drawdown_rank": 0.10
}

# Require all five components for a comparable score.
scorecard["fund_score"] = sum(
    scorecard[col] * weight for col, weight in weights.items()
)

scorecard["score_components_available"] = (
    scorecard[list(weights)].notna().sum(axis=1)
)

scorecard.loc[
    scorecard["score_components_available"] < 5, "fund_score"
] = np.nan

scorecard = scorecard.sort_values(
    "fund_score", ascending=False
)

scorecard["overall_rank"] = (
    scorecard["fund_score"].rank(
        ascending=False, method="min"
    )
)

scorecard.to_csv(
    PROCESSED / "fund_scorecard.csv", index=False
)

# --------------------------------------------------
# 7. TRACKING ERROR AND BENCHMARK COMPARISON
# --------------------------------------------------

latest_date = nav["date"].max()
start_date = latest_date - pd.DateOffset(years=3)

top5 = scorecard.dropna(subset=["fund_score"]).head(5)

nav3 = nav[
    (nav["date"] >= start_date) &
    (nav["date"] <= latest_date)
].copy()

benchmark3 = benchmarks[
    (benchmarks["date"] >= start_date) &
    (benchmarks["date"] <= latest_date)
].copy()

tracking_rows = []
plt.figure(figsize=(15, 8))

# Plot benchmarks normalized to 100.
for name, frame in [
    ("NIFTY50", nifty50),
    ("NIFTY100", nifty100)
]:
    series = frame[
        (frame["date"] >= start_date) &
        (frame["date"] <= latest_date)
    ].copy()

    if not series.empty:
        series["growth"] = (
            (1 + series["benchmark_return"]).cumprod() * 100
        )
        plt.plot(
            series["date"], series["growth"],
            linewidth=2.5, label=name
        )

# Plot top five schemes normalized to 100.
for _, fund in top5.iterrows():
    code = fund["amfi_code"]
    frame = nav3[nav3["amfi_code"] == code].sort_values("date")

    if frame.empty:
        continue

    growth = frame["nav"] / frame["nav"].iloc[0] * 100

    plt.plot(
        frame["date"], growth,
        label=fund["scheme_name"][:35]
    )

    fund_returns = returns[
        (returns["amfi_code"] == code) &
        (returns["date"] >= start_date) &
        (returns["date"] <= latest_date)
    ][["date", "daily_return"]]

    for benchmark_name, benchmark_frame in [
        ("NIFTY50", nifty50),
        ("NIFTY100", nifty100)
    ]:
        aligned = fund_returns.merge(
            benchmark_frame, on="date", how="inner"
        ).dropna()

        tracking_error = (
            (aligned["daily_return"] -
             aligned["benchmark_return"]).std()
            * np.sqrt(TRADING_DAYS)
            if len(aligned) > 1 else np.nan
        )

        tracking_rows.append({
            "amfi_code": code,
            "scheme_name": fund["scheme_name"],
            "benchmark": benchmark_name,
            "tracking_error_annualized": tracking_error,
            "observations": len(aligned)
        })

plt.title("Top 5 Mutual Funds vs Nifty 50 and Nifty 100")
plt.xlabel("Date")
plt.ylabel("Growth of 100")
plt.legend(fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("benchmark_comparison.png", dpi=300)
plt.close()

pd.DataFrame(tracking_rows).to_csv(
    PROCESSED / "tracking_error.csv", index=False
)

# --------------------------------------------------
# 8. EXPORT NOTEBOOK
# --------------------------------------------------

notebook = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# Mutual Fund Performance Analytics - Day 3\n",
                "## Bluestock Mutual Fund Analysis\n",
                "This notebook runs the daily return, CAGR, risk, "
                "alpha-beta, scorecard and benchmark analysis."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "%run day3_analytics.py"
            ]
        }
    ],
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {"name": "python"}
    },
    "nbformat": 4,
    "nbformat_minor": 5
}

with open("Performance_Analytics.ipynb", "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=2)

# --------------------------------------------------
# 9. FINAL REPORT
# --------------------------------------------------

print("\n" + "=" * 55)
print("DAY 3 PERFORMANCE ANALYTICS COMPLETED")
print("=" * 55)

print("\nTOP 10 FUNDS")
print(scorecard[[
    "overall_rank", "scheme_name", "fund_score",
    "cagr_3yr_pct", "sharpe_ratio_calculated"
]].head(10).to_string(index=False))

print("\nGENERATED FILES:")
for file in [
    "Performance_Analytics.ipynb",
    "benchmark_comparison.png",
    "data/processed/daily_returns.csv",
    "data/processed/cagr_comparison.csv",
    "data/processed/fund_scorecard.csv",
    "data/processed/alpha_beta.csv",
    "data/processed/tracking_error.csv"
]:
    print(file)

print("\nDay 3 complete!")
