
import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw")

print("\n===== MUTUAL FUND DATA INGESTION =====")

csv_files = list(RAW_DIR.glob("*.csv"))

if not csv_files:
    print("No CSV files found in data/raw/")
else:
    for file in csv_files:
        print(f"\nFile: {file.name}")

        try:
            df = pd.read_csv(file)

            print("Shape:", df.shape)
            print("\nColumns:")
            print(df.dtypes)
            print("\nFirst 5 rows:")
            print(df.head())

            print("\nMissing values:")
            print(df.isnull().sum())

            print("Duplicate rows:", df.duplicated().sum())

        except Exception as error:
            print("Error:", error)

print("\n===== DATA INGESTION COMPLETED =====")
