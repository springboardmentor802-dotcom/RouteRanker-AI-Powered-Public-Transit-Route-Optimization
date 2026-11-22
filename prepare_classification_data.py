
import pandas as pd
from pathlib import Path
from sklearn.model_selection import StratifiedGroupKFold

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load corrected overcrowding dataset
df = pd.read_csv(
    DATA_DIR / "overcrowding_analysis.csv",
    dtype={"route_id": str}
)

# Select model input features
features = [
    "hour",
    "stop_event_count",
    "hourly_trip_count"
]

# Validate dataset
if df.duplicated(["route_id", "hour"]).any():
    raise ValueError("Duplicate route-hour records found.")

if df[features + ["route_id"]].isna().any().any():
    raise ValueError("Missing feature values found.")

X = df[features]

# Encode classification labels
y = df["overcrowding_status"].map({
    "Balanced": 0,
    "Overcrowded": 1
})

if y.isna().any():
    raise ValueError("Invalid classification labels.")

df["target"] = y

# Split data by route to avoid route overlap
splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

for train_idx, val_idx in splitter.split(
    X, y, groups=df["route_id"]
):
    if (
        y.iloc[train_idx].nunique() == 2
        and y.iloc[val_idx].nunique() == 2
    ):
        break
else:
    raise ValueError("No valid split found.")

train = df.iloc[train_idx].copy()
val = df.iloc[val_idx].copy()

# Verify route separation
overlap = set(train["route_id"]) & set(val["route_id"])

if overlap:
    raise ValueError("Training and validation routes overlap.")

# Validate total records
if len(train) + len(val) != len(df):
    raise ValueError("Record count mismatch.")

# Save prepared datasets
df.to_csv(
    DATA_DIR / "classification_prepared_data.csv",
    index=False
)

train.to_csv(
    DATA_DIR / "classification_train.csv",
    index=False
)

val.to_csv(
    DATA_DIR / "classification_validation.csv",
    index=False
)

# Display results
print("Classification dataset preparation completed!")

print("\nTotal records:", len(df))
print("Training records:", len(train))
print("Validation records:", len(val))

print("Training percentage:",
      round(len(train) / len(df) * 100, 2))

print("Validation percentage:",
      round(len(val) / len(df) * 100, 2))

print("Overlapping routes:", len(overlap))
print("Missing feature values:", X.isna().sum().sum())

print("\nTraining class distribution:")
print(train["overcrowding_status"].value_counts())

print("\nValidation class distribution:")
print(val["overcrowding_status"].value_counts())

print("\nClassification datasets saved successfully!")
