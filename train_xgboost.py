
import pandas as pd
import joblib
from pathlib import Path
from xgboost import XGBClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# Load training and validation datasets
print("Loading classification datasets...")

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

# Encode target labels
label_map = {
    "Balanced": 0,
    "Overcrowded": 1
}

y_train = train["overcrowding_status"].map(label_map)
y_val = val["overcrowding_status"].map(label_map)

# Handle class imbalance
balanced = (y_train == 0).sum()
overcrowded = (y_train == 1).sum()

scale_weight = balanced / overcrowded

print("Training records:", len(train))
print("Validation records:", len(val))
print("Class weight:", round(scale_weight, 2))

# Train XGBoost model
print("\nTraining XGBoost model...")

model = XGBClassifier(
    n_estimators=150,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    scale_pos_weight=scale_weight,
    objective="binary:logistic",
    eval_metric="logloss",
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# Generate predictions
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

print("\nXGBoost training completed!")

print("\nModel Evaluation:")
print("Accuracy:", round(accuracy, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1 Score:", round(f1, 4))
print("Always-Balanced Baseline:",
      round(baseline_accuracy, 4))

print("\nClassification Report:")

print(classification_report(
    y_val,
    predictions,
    labels=[0, 1],
    target_names=["Balanced", "Overcrowded"],
    zero_division=0
))

print("\nConfusion Matrix:")
print(confusion_matrix(
    y_val, predictions, labels=[0, 1]
))

# Save trained model
joblib.dump(
    model,
    MODEL_DIR / "xgboost_model.pkl"
)

# Save evaluation metrics
metrics = pd.DataFrame({
    "model": ["XGBoost"],
    "accuracy": [accuracy],
    "precision": [precision],
    "recall": [recall],
    "f1_score": [f1],
    "baseline_accuracy": [baseline_accuracy]
})

metrics.to_csv(
    REPORT_DIR / "xgboost_metrics.csv",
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
    REPORT_DIR / "xgboost_predictions.csv",
    index=False
)

print("\nXGBoost model saved successfully!")
