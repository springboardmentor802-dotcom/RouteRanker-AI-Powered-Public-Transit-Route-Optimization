
from pathlib import Path
import re

import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


DATA_DIR = Path("processed_data")
OUTPUT_DIR = DATA_DIR / "clustering_results"
N_CLUSTERS = 3

PREFERRED_FEATURES = [
    "total_trips",
    "distinct_directions",
    "mean_trip_duration_minutes",
    "distinct_stops_served",
    "mean_departure_hour",
    "mean_trip_straight_line_distance_km",
]


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")


def process_dataset(input_file):
    dataset_name = input_file.name.replace(
        "_route_features.csv", ""
    )
    output_name = safe_name(dataset_name)

    print("\n" + "=" * 65)
    print(f"Processing: {dataset_name}")
    print("=" * 65)

    df = pd.read_csv(input_file)

    if len(df) < 3:
        raise ValueError("Dataset has fewer than 3 routes.")

    id_column = next(
        (
            col for col in
            ["route_id", "route_short_name", "route_name"]
            if col in df.columns
        ),
        None,
    )

    if id_column:
        route_ids = df[id_column].copy()
    else:
        route_ids = pd.Series(
            [f"row_{i}" for i in range(len(df))],
            name="route_id",
        )

    features = [
        col for col in PREFERRED_FEATURES
        if col in df.columns
        and pd.api.types.is_numeric_dtype(df[col])
    ]

    if len(features) < 2:
        raise ValueError(
            f"Not enough usable preferred features: {features}"
        )

    X = df[features].copy()
    X = X.replace([float("inf"), float("-inf")], float("nan"))

    X = X.dropna(axis=1, how="all")
    X = X.loc[:, X.nunique(dropna=True) > 1]

    if X.shape[1] < 2:
        raise ValueError(
            "Fewer than two informative numerical features remain."
        )

    features_used = list(X.columns)

    imputer = SimpleImputer(strategy="median")
    X_imputed = imputer.fit_transform(X)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)

    cluster_count = min(N_CLUSTERS, len(df) - 1)

    model = KMeans(
        n_clusters=cluster_count,
        random_state=42,
        n_init=10,
    )
    labels = model.fit_predict(X_scaled)

    assignments = pd.DataFrame({
        "route_id": route_ids,
        "cluster": labels,
    })

    assignments_file = (
        OUTPUT_DIR / f"{output_name}_clusters.csv"
    )
    assignments.to_csv(assignments_file, index=False)

    profile_data = X.copy()
    profile_data["cluster"] = labels

    profiles = profile_data.groupby("cluster").agg(
        ["count", "mean", "median"]
    )

    profiles_file = (
        OUTPUT_DIR / f"{output_name}_cluster_profiles.csv"
    )
    profiles.to_csv(profiles_file)

    unique_labels = len(set(labels))
    score = None

    if 2 <= unique_labels < len(df):
        score = silhouette_score(X_scaled, labels)

    if {
        "mean_trip_straight_line_distance_km",
        "total_trips",
    }.issubset(df.columns):

        plot_data = pd.DataFrame({
            "distance_km":
                df["mean_trip_straight_line_distance_km"],
            "total_trips": df["total_trips"],
            "cluster": labels,
        })

        plot_data = plot_data.replace(
            [float("inf"), float("-inf")], float("nan")
        ).dropna(subset=["distance_km", "total_trips"])

        if not plot_data.empty:
            plt.figure(figsize=(9, 6))

            for cluster_id in sorted(plot_data["cluster"].unique()):
                group = plot_data[
                    plot_data["cluster"] == cluster_id
                ]

                plt.scatter(
                    group["distance_km"],
                    group["total_trips"],
                    label=f"Cluster {cluster_id}",
                    alpha=0.7,
                )

            plt.title(f"{dataset_name}: Route Clusters")
            plt.xlabel("Mean straight-line distance (km)")
            plt.ylabel("Scheduled trips")
            plt.legend()
            plt.tight_layout()

            chart_file = (
                OUTPUT_DIR / f"{output_name}_clusters.png"
            )
            plt.savefig(chart_file, dpi=150)
            plt.close()

    counts = pd.Series(labels).value_counts().sort_index()

    print(f"Routes processed: {len(df)}")
    print(f"Features used: {features_used}")
    print(f"Clusters created: {unique_labels}")
    print(
        f"Silhouette score: "
        f"{score if score is not None else 'N/A'}"
    )
    print("Routes per cluster:")
    print(counts.to_string())
    print(f"Assignments saved: {assignments_file}")
    print(f"Profiles saved: {profiles_file}")

    return {
        "dataset": dataset_name,
        "routes": len(df),
        "features_used": ", ".join(features_used),
        "clusters_created": unique_labels,
        "silhouette_score": score,
        "status": "SUCCESS",
        "error": "",
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    input_files = sorted(
        file
        for file in DATA_DIR.glob("*_route_features.csv")
        if file.name != "telangana_route_features.csv"
    )

    if not input_files:
        raise FileNotFoundError(
            f"No *_route_features.csv files found in {DATA_DIR}"
        )

    print("ROUTE RANKER - MULTI-DATASET CLUSTERING")
    print(f"Datasets found: {len(input_files)}")
    print(f"Output folder: {OUTPUT_DIR}")

    summaries = []

    for input_file in input_files:
        try:
            result = process_dataset(input_file)
        except Exception as exc:
            print(f"ERROR processing {input_file.name}: {exc}")

            result = {
                "dataset": input_file.name,
                "routes": None,
                "features_used": "",
                "clusters_created": None,
                "silhouette_score": None,
                "status": "FAILED",
                "error": str(exc),
            }

        summaries.append(result)

    summary_df = pd.DataFrame(summaries)

    summary_file = OUTPUT_DIR / "clustering_summary.csv"
    summary_df.to_csv(summary_file, index=False)

    print("\n" + "=" * 65)
    print("MULTI-DATASET CLUSTERING SUMMARY")
    print("=" * 65)

    print(
        summary_df[
            ["dataset", "routes", "silhouette_score", "status"]
        ].to_string(index=False)
    )

    successful = int((summary_df["status"] == "SUCCESS").sum())
    failed = int((summary_df["status"] == "FAILED").sum())

    print(f"\nSuccessful datasets: {successful}")
    print(f"Failed datasets: {failed}")
    print(f"Summary saved: {summary_file}")
    print(f"All outputs are in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
