import pandas as pd
import joblib
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"
MODEL_DIR = PROJECT_DIR / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Load datasets
routes = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Aggregate route information
routes = routes.groupby("route_id", as_index=False).agg(
    trip_count=("trip_count", "max")
)

# Create hourly features for each route
hourly_features = hourly.groupby("route_id").agg(
    total_stop_events=("stop_event_count", "sum"),
    peak_hourly_events=("stop_event_count", "max"),
    average_hourly_events=("stop_event_count", "mean"),
    active_hours=("hour", "nunique")
).reset_index()

# Combine features
data = routes.merge(
    hourly_features,
    on="route_id",
    how="left"
)

features = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

data[features] = data[features].fillna(0)

# Separate route IDs and model features
route_ids = data["route_id"]
X = data[features]

# Split before scaling to avoid data leakage
X_train, X_val, id_train, id_val = train_test_split(
    X,
    route_ids,
    test_size=0.2,
    random_state=42
)

# Scale features using training data only
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled = scaler.transform(X_val)

# Train K-Means
kmeans = KMeans(
    n_clusters=3,
    random_state=42,
    n_init=10
)

train_clusters = kmeans.fit_predict(X_train_scaled)
val_clusters = kmeans.predict(X_val_scaled)

# Evaluate model
train_score = silhouette_score(
    X_train_scaled,
    train_clusters
)

print("\nK-Means Model Evaluation")
print("------------------------")
print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Training Silhouette Score:", round(train_score, 4))
print("Training Inertia:", round(kmeans.inertia_, 2))

if len(set(val_clusters)) > 1:
    val_score = silhouette_score(
        X_val_scaled,
        val_clusters
    )
    print("Validation Silhouette Score:", round(val_score, 4))
else:
    print("Validation Silhouette Score: Not available")

# Save validation predictions
results = pd.DataFrame({
    "route_id": id_val.values,
    "predicted_cluster": val_clusters
})

results.to_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv",
    index=False
)

# Save trained model and scaler
joblib.dump(kmeans, MODEL_DIR / "kmeans_model.pkl")
joblib.dump(scaler, MODEL_DIR / "kmeans_scaler.pkl")

print("\nK-Means training completed!")
print("Model saved in models folder.")
print("Validation predictions saved in reports folder.")

print("\nValidation cluster distribution:")
print(results["predicted_cluster"].value_counts().sort_index())