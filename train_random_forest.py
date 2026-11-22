
import pandas as pd
import joblib
from pathlib import Path

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# Load validated classification datasets
print("Loading validated classification datasets...")

train = pd.read_csv(
    DATA_DIR / "classification_train.csv",
    dtype={"route_id": str}
)

val = pd.read_csv(
    DATA_DIR / "classification_validation.csv",
    dtype={"route_id": str}
)

# Select input features
features = [
    "hour",
    "stop_event_count",
    "hourly_trip_count"
]

X_train = train[features]
X_val = val[features]

# Load encoded target labels
# Balanced = 0, Overcrowded = 1
y_train = train["target"]
y_val = val["target"]

# Validate route separation
overlap = set(train["route_id"]) & set(val["route_id"])

if overlap:
    raise ValueError("Training and validation routes overlap.")

# Validate input features
if X_train.isna().any().any() or X_val.isna().any().any():
    raise ValueError("Missing feature values found.")

# Validate classification labels
if set(y_train.unique()) != {0, 1}:
    raise ValueError("Invalid training labels.")

if set(y_val.unique()) != {0, 1}:
    raise ValueError("Invalid validation labels.")

print("Total records:", len(train) + len(val))
print("Training records:", len(train))
print("Validation records:", len(val))
print("Overlapping routes:", len(overlap))

# Train Random Forest model
print("\nTraining Random Forest model...")

model = RandomForestClassifier(
    n_estimators=150,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# Model predictions
predictions = model.predict(X_val)

# Evaluate model
accuracy = accuracy_score(y_val, predictions)

precision = precision_score(
    y_val, predictions, zero_division=0
)

recall = recall_score(
    y_val, predictions, zero_division=0
)

f1 = f1_score(
    y_val, predictions, zero_division=0
)

baseline_accuracy = (y_val == 0).mean()

print("\nRandom Forest training completed!")

print("\nModel Evaluation:")
print("Accuracy:", round(accuracy, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1 Score:", round(f1, 4))
print("Always-Balanced Baseline:",
      round(baseline_accuracy, 4))

# Classification report
print("\nClassification Report:")

print(classification_report(
    y_val,
    predictions,
    labels=[0, 1],
    target_names=["Balanced", "Overcrowded"],
    zero_division=0
))

# Confusion matrix
print("\nConfusion Matrix:")

print(confusion_matrix(
    y_val,
    predictions,
    labels=[0, 1]
))

# Save trained model
joblib.dump(
    model,
    MODEL_DIR / "random_forest_model.pkl"
)

# Save evaluation metrics
metrics = pd.DataFrame({
    "model": ["Random Forest"],
    "accuracy": [accuracy],
    "precision": [precision],
    "recall": [recall],
    "f1_score": [f1],
    "baseline_accuracy": [baseline_accuracy]
})

metrics.to_csv(
    REPORT_DIR / "random_forest_metrics.csv",
    index=False
)

# Save validation predictions
results = val.copy()

results["predicted_status"] = pd.Series(
    predictions
).map({
    0: "Balanced",
    1: "Overcrowded"
}).to_numpy()

results.to_csv(
    REPORT_DIR / "random_forest_predictions.csv",
    index=False
)

print("\nRandom Forest model saved successfully!")
print("Validation predictions saved successfully!")
print("Evaluation metrics saved successfully!")
