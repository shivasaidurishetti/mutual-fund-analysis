# Day 4: Mutual Fund Exploratory Data Analysis
# Run from the project root:
# python day4_eda.py

from pathlib import Path
import warnings
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
import nbformat as nbf

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "eda_charts"
OUT.mkdir(parents=True, exist_ok=True)
sns.set_theme(style="whitegrid")

def load_csv(name, required=None):
    path = DATA / name
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Check data/processed.")
    df = pd.read_csv(path)
    if required:
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError(f"{name} is missing columns {missing}. Found: {list(df.columns)}")
    return df

def save_plotly(fig, filename):
    # HTML is always saved. PNG export requires kaleido; install it if unavailable.
    fig.write_html(str(OUT / filename.replace(".png", ".html")))
    try:
        fig.write_image(str(OUT / filename), scale=2)
    except Exception as exc:
        print(f"PNG export skipped for {filename}: {exc}. Run: pip install -U kaleido")

def save_matplotlib(filename):
    plt.tight_layout()
    plt.savefig(OUT / filename, dpi=220, bbox_inches="tight")
    plt.close()

def date_col(df, col):
    df[col] = pd.to_datetime(df[col], errors="coerce")
    return df

def clean_num(series):
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False), errors="coerce")

# Load all relevant processed datasets
nav = load_csv("02_nav_history.csv", ["amfi_code", "date", "nav"])
funds = load_csv("01_fund_master.csv", ["amfi_code", "fund_house", "scheme_name", "category"])
aum = load_csv("03_aum_by_fund_house.csv", ["date", "fund_house"])
sip = load_csv("04_monthly_sip_inflows.csv", ["month", "sip_inflow_crore"])
cat = load_csv("05_category_inflows.csv", ["month", "category", "net_inflow_crore"])
folios = load_csv("06_industry_folio_count.csv", ["month", "total_folios_crore"])
perf = load_csv("07_scheme_performance.csv", ["amfi_code"])
tx = load_csv("08_investor_transactions.csv", ["transaction_date", "transaction_type", "amount_inr", "state", "age_group", "gender", "city_tier"])
holdings = load_csv("09_portfolio_holdings.csv", ["amfi_code", "sector", "weight_pct"])

nav = date_col(nav, "date")
aum = date_col(aum, "date")
sip = date_col(sip, "month")
cat = date_col(cat, "month")
folios = date_col(folios, "month")
tx = date_col(tx, "transaction_date")

for df, cols in [
    (nav, ["nav"]), (aum, ["aum_lakh_crore", "aum_crore"]),
    (sip, ["sip_inflow_crore"]), (cat, ["net_inflow_crore"]),
    (folios, ["total_folios_crore"]), (tx, ["amount_inr"]),
    (holdings, ["weight_pct"])
]:
    for col in cols:
        if col in df.columns:
            df[col] = clean_num(df[col])

# Common time window
nav = nav[(nav.date >= "2022-01-01") & (nav.date <= "2026-12-31")].dropna(subset=["date", "nav"])
# Normalize scheme codes before any joins (CSV files may infer int in one file
# and string in another).
funds["amfi_code"] = funds["amfi_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
nav["amfi_code"] = nav["amfi_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
holdings["amfi_code"] = holdings["amfi_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
perf["amfi_code"] = perf["amfi_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
funds = funds.drop_duplicates("amfi_code")
nav = nav.merge(funds[["amfi_code", "scheme_name", "fund_house", "category"]], on="amfi_code", how="left")
nav["scheme_name"] = nav["scheme_name"].fillna(nav["amfi_code"])
nav["year"] = nav.date.dt.year

# 1. NAV daily trends: 40 schemes, 2022-2026 (interactive Plotly)
nav_plot = nav.sort_values("date")
fig = px.line(nav_plot, x="date", y="nav", color="scheme_name",
              title="Daily NAV Trends — All Schemes (2022–2026)",
              labels={"date":"Date", "nav":"NAV (₹)", "scheme_name":"Scheme"})
fig.update_layout(legend_title_text="Scheme", hovermode="x unified")
fig.add_vrect(x0="2023-01-01", x1="2023-12-31", fillcolor="green", opacity=0.08,
              line_width=0, annotation_text="2023 period", annotation_position="top left")
fig.add_vrect(x0="2024-01-01", x1="2024-12-31", fillcolor="orange", opacity=0.08,
              line_width=0, annotation_text="2024 correction-watch period", annotation_position="top left")
save_plotly(fig, "01_nav_all_schemes.png")

# Also create a normalized NAV chart so funds with different unit NAV scales can be compared.
base = nav_plot.sort_values("date").copy()
base["indexed_nav"] = base["nav"] / base.groupby("scheme_name")["nav"].transform("first") * 100
fig = px.line(base, x="date", y="indexed_nav", color="scheme_name",
              title="Indexed NAV Performance — Base 100",
              labels={"indexed_nav":"Index (first observation = 100)", "date":"Date"})
fig.update_layout(hovermode="x unified")
save_plotly(fig, "02_nav_indexed_all_schemes.png")

# 2. AUM grouped bar by fund house and year (Seaborn)
aum["year"] = aum.date.dt.year
aum_value = "aum_lakh_crore" if "aum_lakh_crore" in aum.columns else "aum_crore"
aum_year = aum[aum.year.between(2022, 2025)].sort_values("date").groupby(["fund_house","year"], as_index=False)[aum_value].last()
plt.figure(figsize=(15, 7))
sns.barplot(data=aum_year, x="fund_house", y=aum_value, hue="year")
plt.title("Year-end AUM by Fund House (2022–2025)")
plt.xlabel("Fund house"); plt.ylabel(aum_value.replace("_", " ").title())
plt.xticks(rotation=45, ha="right")
save_matplotlib("03_aum_by_fund_house_year.png")

# SBI dominance highlight based on actual latest available record
sbi = aum_year[aum_year.fund_house.astype(str).str.contains("SBI", case=False, na=False)]
if not sbi.empty:
    latest_sbi = sbi.sort_values("year").iloc[-1]
    print(f"SBI latest year-end AUM in dataset: {latest_sbi[aum_value]:,.2f} ({aum_value})")

# 3. Monthly SIP inflow time series, Jan 2022–Dec 2025 (Plotly)
sip_period = sip[sip.month.between("2022-01-01", "2025-12-31")].sort_values("month")
fig = px.line(sip_period, x="month", y="sip_inflow_crore", markers=True,
              title="Monthly SIP Inflows (Jan 2022–Dec 2025)",
              labels={"month":"Month", "sip_inflow_crore":"SIP inflow (₹ crore)"})
if not sip_period.empty:
    peak = sip_period.loc[sip_period.sip_inflow_crore.idxmax()]
    fig.add_annotation(x=peak.month, y=peak.sip_inflow_crore,
                       text=f"Peak: ₹{peak.sip_inflow_crore:,.0f} Cr",
                       showarrow=True, arrowhead=2)
save_plotly(fig, "04_monthly_sip_inflows.png")

# 4. Category inflow heatmap
cat_period = cat[cat.month.between("2022-01-01", "2025-12-31")].copy()
cat_period["month_label"] = cat_period.month.dt.strftime("%b %Y")
heat = cat_period.pivot_table(index="category", columns="month_label", values="net_inflow_crore", aggfunc="sum")
# chronological month ordering
heat = heat.reindex(columns=sorted(heat.columns, key=lambda x: pd.to_datetime(x, format="%b %Y")))
plt.figure(figsize=(18, max(5, len(heat) * 0.55)))
sns.heatmap(heat, cmap="RdYlGn", center=0, linewidths=.15)
plt.title("Monthly Net Inflows by Fund Category")
plt.xlabel("Month"); plt.ylabel("Fund category")
plt.xticks(rotation=90)
save_matplotlib("05_category_inflow_heatmap.png")

# 5. Investor demographics: age pie, SIP amount by age boxplot, gender split
tx["transaction_type_clean"] = tx.transaction_type.astype(str).str.strip().str.lower()
sip_tx = tx[tx.transaction_type_clean.str.contains("sip", na=False)].copy()
age_counts = tx["age_group"].fillna("Unknown").value_counts()
plt.figure(figsize=(8, 8))
plt.pie(age_counts.values, labels=age_counts.index, autopct="%1.1f%%", startangle=90)
plt.title("Investor Age Group Distribution")
save_matplotlib("06_age_group_distribution.png")

if not sip_tx.empty:
    plt.figure(figsize=(12, 6))
    sns.boxplot(data=sip_tx, x="age_group", y="amount_inr", showfliers=False)
    plt.title("SIP Transaction Amount by Age Group")
    plt.xlabel("Age group"); plt.ylabel("SIP transaction amount (₹)")
    plt.xticks(rotation=30)
    save_matplotlib("07_sip_amount_by_age_boxplot.png")

gender_counts = tx["gender"].fillna("Unknown").value_counts()
plt.figure(figsize=(8, 6))
sns.barplot(x=gender_counts.index, y=gender_counts.values)
plt.title("Investor Gender Split")
plt.xlabel("Gender"); plt.ylabel("Transaction records")
save_matplotlib("08_gender_split.png")

# 6. Geographic distribution: SIP amount by state and T30/B30 split
if not sip_tx.empty:
    state_sip = sip_tx.groupby("state", dropna=False).amount_inr.sum().sort_values(ascending=False).head(20).reset_index()
    plt.figure(figsize=(11, 8))
    sns.barplot(data=state_sip, y="state", x="amount_inr")
    plt.title("Top States by SIP Transaction Amount")
    plt.xlabel("Total SIP amount (₹)"); plt.ylabel("State")
    save_matplotlib("09_sip_amount_by_state.png")

tier = sip_tx["city_tier"].fillna("Unknown").value_counts() if not sip_tx.empty else tx["city_tier"].fillna("Unknown").value_counts()
plt.figure(figsize=(7, 7))
plt.pie(tier.values, labels=tier.index, autopct="%1.1f%%", startangle=90)
plt.title("SIP Transactions: City Tier Distribution (T30/B30)")
save_matplotlib("10_city_tier_split.png")

# 7. Folio count growth with start/end and milestone labels
folio = folios[folios.month.between("2022-01-01", "2025-12-31")].sort_values("month")
fig = px.line(folio, x="month", y="total_folios_crore", markers=True,
              title="Industry Folio Count Growth (Jan 2022–Dec 2025)",
              labels={"month":"Month", "total_folios_crore":"Folios (crore)"})
if not folio.empty:
    for idx in [0, len(folio)//4, len(folio)//2, (3*len(folio))//4, len(folio)-1]:
        row = folio.iloc[idx]
        fig.add_annotation(x=row.month, y=row.total_folios_crore,
                           text=f"{row.total_folios_crore:.2f} Cr", showarrow=True, arrowhead=1)
save_plotly(fig, "11_folio_count_growth.png")

# 8. NAV return correlation matrix for 10 selected funds
nav10 = nav.sort_values("date").copy()
nav10["daily_return"] = nav10.groupby("amfi_code").nav.pct_change()
# Select ten schemes with the most observations
selected_codes = nav10.groupby("amfi_code").daily_return.count().nlargest(10).index
corr_data = nav10[nav10.amfi_code.isin(selected_codes)].pivot(index="date", columns="scheme_name", values="daily_return")
corr = corr_data.corr()
plt.figure(figsize=(12, 10))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, vmin=-1, vmax=1)
plt.title("Daily NAV Return Correlation — 10 Selected Schemes")
save_matplotlib("12_nav_return_correlation.png")

# 9. Sector allocation donut across equity funds
equity = holdings.merge(funds[["amfi_code","category","scheme_name"]], on="amfi_code", how="left")
equity_mask = equity.category.astype(str).str.contains("equity|large cap|mid cap|small cap|flexi|multi cap|elss", case=False, na=False)
equity_hold = equity[equity_mask].copy()
sector = equity_hold.groupby("sector", dropna=False).weight_pct.sum().sort_values(ascending=False)
if sector.empty:
    sector = holdings.groupby("sector", dropna=False).weight_pct.sum().sort_values(ascending=False)
plt.figure(figsize=(10, 8))
plt.pie(sector.values, labels=sector.index.fillna("Unknown"), autopct="%1.1f%%",
        startangle=90, wedgeprops={"width":0.42})
plt.title("Aggregate Sector Allocation — Equity Fund Holdings")
save_matplotlib("13_sector_allocation_donut.png")

# Additional charts to ensure 15+ visualizations
# 10. Category net inflow annual totals
cat_year = cat_period.assign(year=cat_period.month.dt.year).groupby(["year","category"], as_index=False).net_inflow_crore.sum()
plt.figure(figsize=(13, 6))
sns.barplot(data=cat_year, x="year", y="net_inflow_crore", hue="category")
plt.title("Annual Net Inflows by Category")
plt.xlabel("Year"); plt.ylabel("Net inflow (₹ crore)")
save_matplotlib("14_annual_category_inflows.png")

# 11. Fund house NAV coverage / number of schemes
scheme_counts = funds.groupby("fund_house").scheme_name.nunique().sort_values(ascending=False).head(15).reset_index(name="scheme_count")
plt.figure(figsize=(11, 7))
sns.barplot(data=scheme_counts, y="fund_house", x="scheme_count")
plt.title("Number of Schemes by Fund House")
plt.xlabel("Number of schemes"); plt.ylabel("Fund house")
save_matplotlib("15_scheme_count_by_fund_house.png")

# 12. Distribution of daily NAV returns
plt.figure(figsize=(10, 6))
sns.histplot(nav10.daily_return.dropna(), bins=100, kde=True)
plt.title("Distribution of Daily NAV Returns")
plt.xlabel("Daily return"); plt.ylabel("Frequency")
save_matplotlib("16_daily_return_distribution.png")

# 13. Expense ratio vs 3-year return, if fields exist
if {"expense_ratio_pct","return_3yr_pct"}.issubset(perf.columns):
    plot_perf = perf.copy()
    plot_perf["expense_ratio_pct"] = clean_num(plot_perf["expense_ratio_pct"])
    plot_perf["return_3yr_pct"] = clean_num(plot_perf["return_3yr_pct"])
    if "scheme_name" not in plot_perf.columns:
        plot_perf = plot_perf.merge(funds[["amfi_code","scheme_name"]], on="amfi_code", how="left")
    fig = px.scatter(plot_perf, x="expense_ratio_pct", y="return_3yr_pct",
                     hover_name="scheme_name", title="Expense Ratio vs 3-Year Return")
    save_plotly(fig, "17_expense_vs_return.png")

# 14. Transaction amount distribution by transaction type
plt.figure(figsize=(12, 6))
sns.boxplot(data=tx, x="transaction_type", y="amount_inr", showfliers=False)
plt.title("Transaction Amount Distribution by Transaction Type")
plt.xlabel("Transaction type"); plt.ylabel("Amount (₹)")
plt.xticks(rotation=30)
save_matplotlib("18_transaction_amount_by_type.png")

# 15. Monthly SIP accounts trend, if available
if "active_sip_accounts_crore" in sip.columns:
    plt.figure(figsize=(11, 6))
    sns.lineplot(data=sip_period, x="month", y="active_sip_accounts_crore", marker="o")
    plt.title("Active SIP Accounts Trend")
    plt.xlabel("Month"); plt.ylabel("Active SIP accounts (crore)")
    save_matplotlib("19_active_sip_accounts.png")

# Ten evidence-led findings (values are computed from supplied data)
findings = []
def add_finding(sentence, chart):
    findings.append((sentence, chart))

if not nav.empty:
    first_nav, last_nav = nav.date.min().date(), nav.date.max().date()
    add_finding(f"The NAV dataset covers {nav.scheme_name.nunique()} schemes from {first_nav} to {last_nav}; see the all-scheme NAV trend.", "01_nav_all_schemes.png")
if not aum_year.empty:
    top_aum = aum_year.sort_values(aum_value).iloc[-1]
    add_finding(f"{top_aum.fund_house} has the highest recorded year-end AUM in the selected annual comparison ({top_aum[aum_value]:,.2f} {aum_value}); see the grouped AUM chart.", "03_aum_by_fund_house_year.png")
if not sip_period.empty:
    peak_sip = sip_period.loc[sip_period.sip_inflow_crore.idxmax()]
    add_finding(f"Monthly SIP inflows peak at ₹{peak_sip.sip_inflow_crore:,.0f} crore in {peak_sip.month:%b %Y} within the selected period; see the SIP time-series.", "04_monthly_sip_inflows.png")
if not cat_period.empty:
    top_cat = cat_period.groupby("category").net_inflow_crore.sum().idxmax()
    add_finding(f"{top_cat} records the largest cumulative net inflow across the displayed period; see the category heatmap.", "05_category_inflow_heatmap.png")
if not age_counts.empty:
    add_finding(f"{age_counts.idxmax()} is the largest age-group segment by transaction-record count; see the age distribution chart.", "06_age_group_distribution.png")
if not gender_counts.empty:
    add_finding(f"{gender_counts.idxmax()} is the most frequent gender category in the transaction records; see the gender split chart.", "08_gender_split.png")
if not sip_tx.empty and not state_sip.empty:
    add_finding(f"{state_sip.iloc[0]['state']} has the highest SIP transaction amount among states in the top-20 comparison; see the geographic bar chart.", "09_sip_amount_by_state.png")
if not folio.empty:
    add_finding(f"Industry folios change from {folio.iloc[0].total_folios_crore:.2f} crore to {folio.iloc[-1].total_folios_crore:.2f} crore over the displayed period; see the folio growth chart.", "11_folio_count_growth.png")
if not corr.empty:
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack()
    if not upper.empty:
        pair = upper.idxmax()
        add_finding(f"The strongest positive pairwise daily-return correlation among the selected schemes is {upper.max():.2f} ({pair[0]} and {pair[1]}); see the correlation heatmap.", "12_nav_return_correlation.png")
if not sector.empty:
    add_finding(f"{sector.idxmax()} is the largest aggregate sector by summed holding weight in the equity-fund subset; see the sector donut.", "13_sector_allocation_donut.png")

# Notebook: markdown findings + executable code + chart gallery
notebook = nbf.v4.new_notebook()
cells = [
    nbf.v4.new_markdown_cell("# Mutual Fund Analysis — Day 4 Exploratory Data Analysis\n\nThis notebook explores NAV trends, AUM, SIP flows, category flows, investor demographics, geography, folio growth, return correlations and sector allocation. Charts are exported to `reports/eda_charts/`."),
    nbf.v4.new_markdown_cell("## Data sources\n\nThe notebook uses the cleaned CSV datasets in `data/processed/`. Findings are computed from the supplied dataset; they are not hard-coded to expected headline values.")
]
cells.append(nbf.v4.new_code_cell("%run day4_eda.py"))
cells.append(nbf.v4.new_markdown_cell("## 10 key EDA findings\n\n" + "\n".join([f"{i+1}. **{s}** Supporting chart: `{c}`." for i,(s,c) in enumerate(findings)])))
cells.append(nbf.v4.new_markdown_cell("## Exported chart gallery\n\nThe PNG files below are saved in `reports/eda_charts/`."))
for png in sorted(OUT.glob("*.png")):
    rel = png.relative_to(ROOT).as_posix()
    cells.append(nbf.v4.new_markdown_cell(f"### {png.stem.replace('_',' ').title()}\n\n![{png.stem}]({rel})"))
notebook["cells"] = cells
notebook["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"}
}
nb_path = ROOT / "EDA_Analysis.ipynb"
nbf.write(notebook, nb_path)

print("\nDAY 4 EDA COMPLETE")
print(f"Charts folder: {OUT}")
print(f"Notebook created: {nb_path}")
print(f"PNG charts created: {len(list(OUT.glob('*.png')))}")
print(f"HTML interactive charts created: {len(list(OUT.glob('*.html')))}")
print(f"Key findings generated: {len(findings)}")
print("If Plotly PNG export failed, install kaleido: pip install -U kaleido")
