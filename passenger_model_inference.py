
import pandas as pd
import joblib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

# Load trained XGBoost model
print("Loading tuned XGBoost model...")

saved_model = joblib.load(
    MODEL_DIR / "tuned_xgboost_model.pkl"
)

model = saved_model["model"]
threshold = saved_model["threshold"]
features = saved_model["features"]

# Load validation dataset
df = pd.read_csv(
    DATA_DIR / "classification_validation.csv",
    dtype={"route_id": str}
)

# Verify unseen routes
train = pd.read_csv(
    DATA_DIR / "classification_train.csv",
    dtype={"route_id": str}
)

if set(train["route_id"]) & set(df["route_id"]):
    raise ValueError("Training and validation routes overlap.")

# Generate predictions
probabilities = model.predict_proba(
    df[features]
)[:, 1]

predictions = (
    probabilities >= threshold
).astype(int)

df["overcrowding_model_score"] = probabilities

df["predicted_status"] = pd.Series(
    predictions
).map({
    0: "Balanced",
    1: "Overcrowded"
}).to_numpy()

# Generate preliminary recommendations
df["recommendation"] = (
    "Maintain schedule and monitor"
)

df.loc[
    df["predicted_status"] == "Overcrowded",
    "recommendation"
] = "Review possibility of additional trips"

df["prediction_type"] = "Simulation-based"

# Save inference results
df.to_csv(
    REPORT_DIR / "passenger_inference_results.csv",
    index=False
)

# Extract predicted overcrowding records
overcrowded = df[
    df["predicted_status"] == "Overcrowded"
].sort_values(
    "overcrowding_model_score",
    ascending=False
)

overcrowded.to_csv(
    REPORT_DIR / "predicted_overcrowded_routes.csv",
    index=False
)

# Display results
print("\nPassenger model inference completed!")
print("Model: Tuned XGBoost")
print("Threshold:", round(threshold, 2))
print("Total records:", len(df))
print("Unique routes:", df["route_id"].nunique())

print("\nPrediction Summary:")
print(df["predicted_status"].value_counts())

print("\nTop 10 predicted overcrowding records:")

print(overcrowded[[
    "route_id",
    "hour",
    "overcrowding_model_score",
    "predicted_status",
    "recommendation"
]].head(10).round(4).to_string(index=False))

print("\nInference reports saved successfully!")
