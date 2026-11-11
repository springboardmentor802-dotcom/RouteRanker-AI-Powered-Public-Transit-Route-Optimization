
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_DIR / "reports"

# Load K-Means inference results
df = pd.read_csv(
    REPORT_DIR / "kmeans_inference_results.csv"
)

# Generate schedule-based suggestions
def generate_suggestion(activity):

    if activity == "Low Scheduled Activity":
        return "Review scheduled trip frequency"

    elif activity == "Medium Scheduled Activity":
        return "Maintain and monitor current schedule"

    elif activity == "High Scheduled Activity":
        return "Review possibility of additional scheduled trips"

    else:
        return "Further analysis required"


df["optimization_suggestion"] = df["activity_level"].apply(
    generate_suggestion
)

# Save optimization suggestions
output_file = REPORT_DIR / "route_optimization_suggestions.csv"

df.to_csv(output_file, index=False)

# Display summary
print("ROUTE OPTIMIZATION SUGGESTIONS")
print("------------------------------")

print("\nTotal routes analysed:", len(df))

print("\nSuggestion Distribution:")
print(df["optimization_suggestion"].value_counts())

print("\nSample Suggestions:")
print(
    df[
        ["route_id", "activity_level", "optimization_suggestion"]
    ].head(15).to_string(index=False)
)

print("\nOptimization suggestions generated successfully!")
print("Saved:", output_file)
