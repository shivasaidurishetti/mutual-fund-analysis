
import requests
import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

funds = {
    "HDFC_Top_100": "125497",
    "SBI_Bluechip": "119551",
    "ICICI_Bluechip": "120503",
    "Nippon_Large_Cap": "118632",
    "Axis_Bluechip": "119092",
    "Kotak_Bluechip": "120841"
}

all_data = []

for fund_name, scheme_code in funds.items():
    print(f"\nFetching {fund_name}...")

    url = f"https://api.mfapi.in/mf/{scheme_code}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        result = response.json()

        nav_data = pd.DataFrame(result["data"])
        nav_data["date"] = pd.to_datetime(
            nav_data["date"], format="%d-%m-%Y", errors="coerce"
        )
        nav_data["nav"] = pd.to_numeric(
            nav_data["nav"], errors="coerce"
        )
        nav_data["scheme_code"] = scheme_code
        nav_data["fund_name"] = fund_name

        nav_data.to_csv(
            RAW_DIR / f"{fund_name}_nav.csv", index=False
        )

        all_data.append(nav_data)
        print(f"Saved {len(nav_data)} NAV records.")

    except Exception as error:
        print(f"Error fetching {fund_name}: {error}")

if all_data:
    combined = pd.concat(all_data, ignore_index=True)
    combined.to_csv(RAW_DIR / "live_nav_all_funds.csv", index=False)
    print("\nCombined NAV data saved successfully.")
else:
    print("\nNo NAV data was downloaded.")

print("\nNAV FETCH COMPLETED.")
