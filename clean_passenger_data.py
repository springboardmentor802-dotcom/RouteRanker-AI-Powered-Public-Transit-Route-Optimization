import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load passenger dataset
df = pd.read_csv(
    DATA_DIR / "bmtc_passenger_history.csv",
    encoding="utf-8-sig"
)

# Clean parameter names
df["Parameter"] = df["Parameter"].str.replace(
    r"\s+", " ", regex=True
).str.strip()

df = df.set_index("Parameter")

# Extract passenger details
passenger_data = pd.DataFrame({
    "year": df.columns,

    "daily_passengers_lakh": pd.to_numeric(
        df.loc["Passengers carried per day (Lakh)"],
        errors="coerce"
    ).to_numpy(),

    "passenger_load_factor": pd.to_numeric(
        df.loc["Passenger load factor ()"],
        errors="coerce"
    ).to_numpy()
})

# Convert lakh into actual numerical count
passenger_data["daily_passengers"] = (
    passenger_data["daily_passengers_lakh"] * 100000
).round().astype("Int64")

# Save cleaned dataset
passenger_data.to_csv(
    DATA_DIR / "cleaned_passenger_data.csv",
    index=False
)

print("Passenger data cleaned successfully!")
print(passenger_data.to_string(index=False))