import pandas as pd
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
