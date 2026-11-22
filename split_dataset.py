import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

PROJECT_DIR = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_DIR / "reports"

# Load prepared clustering dataset
df = pd.read_csv(REPORT_DIR / "clustering_prepared_data.csv")

# Separate route ID and numerical features
X = df.drop(columns=["route_id"])
route_ids = df["route_id"]

# Split into 80% training and 20% validation
X_train, X_val, id_train, id_val = train_test_split(
    X,
    route_ids,
    test_size=0.20,
    random_state=42
)

# Add route IDs back for identification
train_df = X_train.copy()
train_df.insert(0, "route_id", id_train)

val_df = X_val.copy()
val_df.insert(0, "route_id", id_val)

# Save datasets
train_df.to_csv(REPORT_DIR / "clustering_train.csv", index=False)
val_df.to_csv(REPORT_DIR / "clustering_validation.csv", index=False)

print("Dataset splitting completed!")
print("Training records:", len(train_df))
print("Validation records:", len(val_df))
print("Training percentage:", round(len(train_df) / len(df) * 100, 2))
print("Validation percentage:", round(len(val_df) / len(df) * 100, 2))