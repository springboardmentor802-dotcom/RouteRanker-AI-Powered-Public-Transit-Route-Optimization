
import pandas as pd
import numpy as np
import joblib
from pathlib import Path

from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from xgboost import XGBClassifier

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

# Load validated datasets
train = pd.read_csv(
    DATA_DIR / "classification_train.csv",
    dtype={"route_id": str}
)

val = pd.read_csv(
    DATA_DIR / "classification_validation.csv",
    dtype={"route_id": str}
)

# Input features
features = [
    "hour",
    "stop_event_count",
    "hourly_trip_count"
]

X_train = train[features]
X_val = val[features]

# Use encoded target labels
y_train = train["target"]
y_val = val["target"]

# Verify route separation
if set(train["route_id"]) & set(val["route_id"]):
    raise ValueError("Training and validation routes overlap.")

# Calculate class weight automatically
def calculate_class_weight(labels):
    balanced = (labels == 0).sum()
    overcrowded = (labels == 1).sum()

    if balanced == 0 or overcrowded == 0:
        raise ValueError("Both classes must be available.")

    return balanced / overcrowded

scale_weight = calculate_class_weight(y_train)

print("Training records:", len(train))
print("Validation records:", len(val))
print("XGBoost class weight:", round(scale_weight, 2))

# Model configurations
models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=150,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ),

    "XGBoost": XGBClassifier(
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
}

# Grouped cross-validation
cv = StratifiedGroupKFold(
    n_splits=3,
    shuffle=True,
    random_state=42
)

splits = list(cv.split(
    X_train,
    y_train,
    groups=train["route_id"]
))

results = []

for name, model in models.items():

    print(f"\nImproving {name}...")

    # Generate out-of-fold probabilities
    probabilities = np.zeros(len(train))

    for fold, (train_idx, test_idx) in enumerate(
        splits, start=1
    ):

        print(f"Training fold {fold}/3...")

        fold_model = clone(model)

        fold_y = y_train.iloc[train_idx]

        # Calculate class weight using each fold only
        if name == "XGBoost":
            fold_model.set_params(
                scale_pos_weight=calculate_class_weight(
                    fold_y
                )
            )

        fold_model.fit(
            X_train.iloc[train_idx],
            fold_y
        )

        probabilities[test_idx] = (
            fold_model.predict_proba(
                X_train.iloc[test_idx]
            )[:, 1]
        )

    # Threshold tuning using training data only
    best_threshold = 0.5
    best_f1 = -1

    for threshold in np.round(
        np.arange(0.05, 1.0, 0.05), 2
    ):

        predictions = (
            probabilities >= threshold
        ).astype(int)

        score = f1_score(
            y_train,
            predictions,
            zero_division=0
        )

        if score > best_f1:
            best_f1 = score
            best_threshold = float(threshold)

    # Train final model
    model.fit(X_train, y_train)

    val_probabilities = model.predict_proba(X_val)[:, 1]

    predictions = (
        val_probabilities >= best_threshold
    ).astype(int)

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

    print("Best threshold:", round(best_threshold, 2))
    print("Cross-validation F1:", round(best_f1, 4))
    print("Validation Accuracy:", round(accuracy, 4))
    print("Validation Precision:", round(precision, 4))
    print("Validation Recall:", round(recall, 4))
    print("Validation F1 Score:", round(f1, 4))

    print("\nConfusion Matrix:")
    print(confusion_matrix(
        y_val, predictions, labels=[0, 1]
    ))

    # Save tuned model and threshold
    file_name = name.lower().replace(" ", "_")

    joblib.dump(
        {
            "model": model,
            "threshold": best_threshold,
            "features": features
        },
        MODEL_DIR / f"tuned_{file_name}_model.pkl"
    )

    # Store evaluation results
    results.append({
        "model": name,
        "threshold": best_threshold,
        "cv_f1_score": best_f1,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1
    })

# Generate final comparison
comparison = pd.DataFrame(results)

comparison.to_csv(
    REPORT_DIR / "tuned_classification_comparison.csv",
    index=False
)

print("\nTuned Model Comparison:")
print(comparison.round(4).to_string(index=False))

# Select model using training cross-validation F1
best = comparison.loc[
    comparison["cv_f1_score"].idxmax()
]

print("\nSelected Model:", best["model"])
print("Selected Threshold:", round(best["threshold"], 2))
print("Validation F1 Score:", round(best["f1_score"], 4))

print("\nModel tuning completed successfully!")
