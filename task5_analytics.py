from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
OUT = ROOT / "reports"
OUT.mkdir(parents=True, exist_ok=True)

def read_csv(name):
    p = DATA / name
    if not p.exists():
        raise FileNotFoundError(f"Required file not found: {p}")
    return pd.read_csv(p)

def norm_code(s):
    return s.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()

print("Loading datasets...")
nav = read_csv("02_nav_history.csv")
funds = read_csv("01_fund_master.csv")
tx = read_csv("08_investor_transactions.csv")
perf = read_csv("07_scheme_performance.csv")
hold = read_csv("09_portfolio_holdings.csv")

for df in (nav, funds, tx, perf, hold):
    if "amfi_code" in df.columns:
        df["amfi_code"] = norm_code(df["amfi_code"])

nav["date"] = pd.to_datetime(nav["date"], errors="coerce")
nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")
nav = nav.dropna(subset=["date", "nav"]).sort_values(["amfi_code", "date"])
nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
returns = nav.pivot(index="date", columns="amfi_code", values="daily_return")

# 1. Historical VaR and CVaR
rows = []
for code in returns:
    r = returns[code].dropna()
    if r.empty:
        continue
    var = r.quantile(0.05)
    cvar = r[r <= var].mean()
    rows.append({"amfi_code": code, "observations": len(r),
                 "VaR_95_return_pct": var*100, "CVaR_95_return_pct": cvar*100,
                 "VaR_95_loss_pct": -var*100, "CVaR_95_loss_pct": -cvar*100})
var_df = pd.DataFrame(rows).merge(
    funds[["amfi_code", "scheme_name"]].drop_duplicates("amfi_code"),
    on="amfi_code", how="left")
var_df.to_csv(OUT / "var_cvar_report.csv", index=False)

# 2. Rolling 90-observation annualized Sharpe
rf = 0.065 / 252
excess = returns - rf
rolling = excess.rolling(90).mean() / excess.rolling(90).std() * np.sqrt(252)
rolling.to_csv(OUT / "rolling_90d_sharpe.csv")
codes = returns.count().sort_values(ascending=False).head(5).index
plt.figure(figsize=(12, 6))
for code in codes:
    found = funds.loc[funds.amfi_code == code, "scheme_name"]
    plt.plot(rolling.index, rolling[code], label=found.iloc[0] if len(found) else code)
plt.title("Rolling 90-Day Annualized Sharpe Ratio")
plt.xlabel("Date"); plt.ylabel("Sharpe Ratio"); plt.legend(fontsize=8); plt.grid(alpha=.25)
plt.tight_layout()
plt.savefig(OUT / "rolling_sharpe_chart.png", dpi=160)
plt.close()

# 3. Investor cohorts by first transaction year
tx["transaction_date"] = pd.to_datetime(tx["transaction_date"], errors="coerce")
tx["amount_inr"] = pd.to_numeric(tx["amount_inr"], errors="coerce").fillna(0)
tx["transaction_type"] = tx["transaction_type"].astype(str)
tx["first_date"] = tx.groupby("investor_id")["transaction_date"].transform("min")
tx["cohort_year"] = tx["first_date"].dt.year
is_sip = tx.transaction_type.str.contains("SIP", case=False, na=False)
cohorts = []
for year, g in tx.dropna(subset=["cohort_year"]).groupby("cohort_year"):
    s = g[is_sip.loc[g.index]]
    top = s.groupby("amfi_code").amount_inr.sum().idxmax() if len(s) else None
    nm = funds.loc[funds.amfi_code == str(top), "scheme_name"] if top is not None else []
    cohorts.append({"cohort_year": int(year), "investor_count": g.investor_id.nunique(),
                    "total_invested_inr": g.amount_inr.sum(),
                    "avg_sip_amount_inr": s.amount_inr.mean() if len(s) else np.nan,
                    "sip_total_inr": s.amount_inr.sum(),
                    "sip_transactions": len(s),
                    "top_sip_fund": nm.iloc[0] if len(nm) else top})
pd.DataFrame(cohorts).to_csv(OUT / "investor_cohort_analysis.csv", index=False)

# 4. SIP continuity and 35-day risk flag
sip = tx[is_sip].dropna(subset=["transaction_date"]).sort_values(["investor_id", "transaction_date"])
continuity = []
for investor, g in sip.groupby("investor_id"):
    dates = g.transaction_date.drop_duplicates().sort_values()
    if len(dates) >= 6:
        gaps = dates.diff().dt.days.dropna()
        continuity.append({"investor_id": investor, "sip_dates": len(dates),
                           "average_gap_days": gaps.mean(),
                           "at_risk_over_35_days": bool((gaps > 35).any())})
pd.DataFrame(continuity).to_csv(OUT / "sip_continuity_analysis.csv", index=False)

# 5. Risk-grade recommender
grade = next((c for c in ["risk_grade", "risk_category", "risk_level"] if c in perf.columns), None)
sharpe_col = next((c for c in ["sharpe_ratio", "sharpe_ratio_calculated", "sharpe"] if c in perf.columns), None)
if grade:
    if sharpe_col:
        perf["_sharpe"] = pd.to_numeric(perf[sharpe_col], errors="coerce")
    else:
        perf["_sharpe"] = perf.amfi_code.map((returns.mean() - rf) / returns.std() * np.sqrt(252))
    rec = perf[["amfi_code", grade, "_sharpe"]].merge(
        funds[["amfi_code", "scheme_name"]].drop_duplicates("amfi_code"),
        on="amfi_code", how="left").rename(columns={grade:"risk_grade", "_sharpe":"sharpe_ratio"})
    rec.to_csv(OUT / "recommender_sharpe.csv", index=False)
    recommender = """import pandas as pd
from pathlib import Path
p = Path(__file__).resolve().parent / "reports" / "recommender_sharpe.csv"
df = pd.read_csv(p)
choice = input("Risk appetite (Low / Moderate / High): ").strip().lower()
terms = {"low":["low","conservative"], "moderate":["moderate","medium"], "high":["high","aggressive"]}
if choice not in terms:
    print("Please enter Low, Moderate, or High.")
else:
    mask = df.risk_grade.astype(str).str.lower().apply(lambda x: any(t in x for t in terms[choice]))
    result = df[mask].sort_values("sharpe_ratio", ascending=False).head(3)
    if result.empty:
        print("No matches. Available grades:", sorted(df.risk_grade.dropna().astype(str).unique()))
    else:
        print(result[["scheme_name","risk_grade","sharpe_ratio"]].to_string(index=False))
"""
    (ROOT / "recommender.py").write_text(recommender, encoding="utf-8")
else:
    print("WARNING: no risk_grade/risk_category/risk_level column found; recommender skipped.")

# 6. Sector HHI for equity schemes
equity_mask = pd.Series(False, index=funds.index)
for c in ["category", "sub_category"]:
    if c in funds.columns:
        equity_mask |= funds[c].astype(str).str.contains("equity", case=False, na=False)
equity_codes = set(funds.loc[equity_mask, "amfi_code"])
hold["weight_pct"] = pd.to_numeric(hold["weight_pct"], errors="coerce")
hhi_rows = []
for code, g in hold[hold.amfi_code.isin(equity_codes)].dropna(subset=["sector","weight_pct"]).groupby("amfi_code"):
    total = g.weight_pct.sum()
    if total > 0:
        shares = g.groupby("sector").weight_pct.sum() / total
        hhi_rows.append({"amfi_code":code, "sector_HHI":(shares**2).sum(), "sector_count":len(shares)})
pd.DataFrame(hhi_rows).merge(
    funds[["amfi_code","scheme_name"]].drop_duplicates("amfi_code"),
    on="amfi_code", how="left").to_csv(OUT / "sector_hhi_by_fund.csv", index=False)

# 7. Advanced analytics notebook
insights = [
"VaR is the 5th-percentile daily return; CVaR is the average return at or below that threshold.",
"Rolling Sharpe shows how risk-adjusted performance changes over time, unlike a single full-period value.",
"Investor cohorts compare contribution behavior and SIP fund preferences by first-investment year.",
"A SIP gap above 35 days is a monitoring flag, not definitive evidence that an investor has stopped investing.",
"Sector HHI rises as a fund's equity holdings become concentrated in fewer sectors."
]
cells = [
 {"cell_type":"markdown","metadata":{},"source":["# Advanced Analytics — Day 5\\n","## Key insights and methodology\\n"] + [f"- {x}\\n" for x in insights] + ["\\nRun `python day5_analytics.py` from the project root to refresh the outputs.\\n"]},
 {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":["import pandas as pd\\n","from pathlib import Path\\n","reports = Path('reports')\\n","for name in ['var_cvar_report.csv','investor_cohort_analysis.csv','sip_continuity_analysis.csv','sector_hhi_by_fund.csv']:\\n","    p = reports / name\\n","    print('\\\\n', name)\\n","    display(pd.read_csv(p).head() if p.exists() else 'Run day5_analytics.py first')\\n"]}
]
notebook = {"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},"nbformat":4,"nbformat_minor":5}
(ROOT / "Advanced_Analytics.ipynb").write_text(json.dumps(notebook, indent=2), encoding="utf-8")

print("\\nDAY 5 ANALYTICS COMPLETE")
for p in sorted(OUT.glob("*")):
    if p.is_file():
        print(" -", p.relative_to(ROOT))
print(" - Advanced_Analytics.ipynb")
if (ROOT / "recommender.py").exists():
    print(" - recommender.py")
