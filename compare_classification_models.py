
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

# Load model evaluation results
rf = pd.read_csv(
    REPORT_DIR / "random_forest_metrics.csv"
)

xgb = pd.read_csv(
    REPORT_DIR / "xgboost_metrics.csv"
)

# Combine model results
comparison = pd.concat(
    [rf, xgb],
    ignore_index=True
)

# Save comparison report
comparison.to_csv(
    REPORT_DIR / "classification_model_comparison.csv",
    index=False
)

# Display model comparison
print("Classification Model Comparison:")
print(comparison.round(4).to_string(index=False))

# Select model based on F1-score
best_model = comparison.loc[
    comparison["f1_score"].idxmax()
]

print("\nBest baseline model based on F1-score:")
print(best_model["model"])
print("F1 Score:", round(best_model["f1_score"], 4))

# Create comparison graph
metrics = [
    "accuracy",
    "precision",
    "recall",
    "f1_score"
]

plot_data = comparison.set_index("model")[metrics].T * 100

ax = plot_data.plot(
    kind="bar",
    figsize=(10, 6),
    color=["steelblue", "orange"]
)

plt.title("Random Forest vs XGBoost")
plt.xlabel("Evaluation Metrics")
plt.ylabel("Score (%)")
plt.ylim(0, 110)
plt.xticks(rotation=0)
plt.legend(title="Model")
plt.grid(axis="y", alpha=0.3)

for container in ax.containers:
    ax.bar_label(container, fmt="%.2f", padding=3)

plt.tight_layout()

plt.savefig(
    REPORT_DIR / "classification_model_comparison.png",
    dpi=150
)

plt.close()

print("\nModel comparison completed successfully!")
print("Comparison CSV and graph generated.")
