
from pathlib import Path
import re

import pandas as pd
import matplotlib.pyplot as plt

from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


DATA_DIR = Path("processed_data")
OUTPUT_DIR = DATA_DIR / "kmeans_evaluation"

MIN_K = 2
MAX_K = 8
N_INIT = 20
SILHOUETTE_SAMPLE_SIZE = 2000
RANDOM_STATE = 42

# Existing six-feature configuration.
BASELINE_FEATURES = [
    "total_trips",
    "distinct_directions",
    "mean_trip_duration_minutes",
    "distinct_stops_served",
    "mean_departure_hour",
    "mean_trip_straight_line_distance_km",
]

# Alternative configuration excludes mean trip duration.
DURATION_EXCLUDED_FEATURES = [
    "total_trips",
    "distinct_directions",
    "distinct_stops_served",
    "mean_departure_hour",
    "mean_trip_straight_line_distance_km",
]

FEATURE_CONFIGS = {
    "baseline_6_features": BASELINE_FEATURES,
    "without_duration_5_features": DURATION_EXCLUDED_FEATURES,
}


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")


def prepare_features(df, preferred_features):
    available = [
        col for col in preferred_features
        if col in df.columns
    ]

    if len(available) < 2:
        raise ValueError(
            f"Fewer than two preferred features available: {available}"
        )

    X = df[available].copy()

    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce")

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

    return X, X_scaled, features_used


def evaluate_configuration(dataset_name, df, route_ids,
                           config_name, preferred_features):

    print(f"\n  Configuration: {config_name}")

    X, X_scaled, features_used = prepare_features(
        df, preferred_features
    )

    route_count = len(df)
    max_k = min(MAX_K, route_count - 1)

    if max_k < MIN_K:
        raise ValueError("Not enough routes for K evaluation.")

    print(f"  Routes: {route_count}")
    print(f"  Features: {features_used}")
    print(f"  Evaluating K={MIN_K} to K={max_k}")

    metrics = []
    cluster_sizes = []
    best_score = float("-inf")
    best_result = None

    for k in range(MIN_K, max_k + 1):

        model = KMeans(
            n_clusters=k,
            random_state=RANDOM_STATE,
            n_init=N_INIT,
            max_iter=300,
        )

        labels = model.fit_predict(X_scaled)
        unique_labels = len(set(labels))

        score = None

        if 2 <= unique_labels < route_count:
            score = silhouette_score(
                X_scaled,
                labels,
                sample_size=min(
                    SILHOUETTE_SAMPLE_SIZE, route_count
                ),
                random_state=RANDOM_STATE,
            )

        metrics.append({
            "dataset": dataset_name,
            "feature_configuration": config_name,
            "routes": route_count,
            "features_used": ", ".join(features_used),
            "k": k,
            "inertia": model.inertia_,
            "silhouette_score": score,
            "clusters_created": unique_labels,
        })

        counts = pd.Series(labels).value_counts().sort_index()

        for cluster_id, count in counts.items():
            cluster_sizes.append({
                "dataset": dataset_name,
                "feature_configuration": config_name,
                "k": k,
                "cluster": int(cluster_id),
                "route_count": int(count),
            })

        if score is not None and score > best_score:
            best_score = score
            best_result = {
                "k": k,
                "labels": labels.copy(),
                "score": score,
                "features": features_used,
            }

        print(
            f"    K={k} | Inertia={model.inertia_:.2f} "
            f"| Silhouette={score if score is not None else 'N/A'}"
        )

    if best_result is None:
        raise ValueError("No valid silhouette score was produced.")

    output_name = safe_name(dataset_name + "_" + config_name)

    # Elbow chart
    metric_df = pd.DataFrame(metrics)

    plt.figure(figsize=(8, 5))
    plt.plot(
        metric_df["k"],
        metric_df["inertia"],
        marker="o",
    )
    plt.xticks(metric_df["k"])
    plt.xlabel("Number of clusters (K)")
    plt.ylabel("Inertia")
    plt.title(f"{dataset_name} - {config_name}: Elbow Evaluation")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        OUTPUT_DIR / f"{output_name}_elbow.png",
        dpi=150,
    )
    plt.close()

    # Silhouette chart
    valid_scores = metric_df.dropna(subset=["silhouette_score"])

    plt.figure(figsize=(8, 5))
    plt.plot(
        valid_scores["k"],
        valid_scores["silhouette_score"],
        marker="o",
    )
    plt.xticks(metric_df["k"])
    plt.xlabel("Number of clusters (K)")
    plt.ylabel("Silhouette score")
    plt.title(
        f"{dataset_name} - {config_name}: Silhouette Evaluation"
    )
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        OUTPUT_DIR / f"{output_name}_silhouette.png",
        dpi=150,
    )
    plt.close()

    # Best-silhouette K assignments
    best_labels = best_result["labels"]

    assignments = pd.DataFrame({
        "route_id": route_ids,
        "cluster": best_labels,
    })
    assignments.insert(0, "dataset", dataset_name)
    assignments.insert(1, "feature_configuration", config_name)
    assignments.insert(2, "selected_k", best_result["k"])

    profile_data = X.copy()
    profile_data["cluster"] = best_labels

    profiles = profile_data.groupby("cluster").agg(
        ["count", "mean", "median"]
    )
    profiles.columns = [
        f"{feature}_{statistic}"
        for feature, statistic in profiles.columns
    ]
    profiles.insert(0, "dataset", dataset_name)
    profiles.insert(1, "feature_configuration", config_name)
    profiles.insert(2, "selected_k", best_result["k"])
    profiles = profiles.reset_index()

    print(
        f"  Best silhouette K: {best_result['k']} "
        f"({best_result['score']:.4f})"
    )

    return {
        "metrics": metrics,
        "cluster_sizes": cluster_sizes,
        "assignments": assignments,
        "profiles": profiles,
        "best_k": best_result["k"],
        "best_silhouette": best_result["score"],
        "features_used": ", ".join(features_used),
        "status": "SUCCESS",
        "error": "",
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Exclude the older alternate Telangana file.
    input_files = sorted(
        file for file in DATA_DIR.glob("*_route_features.csv")
        if file.name != "telangana_route_features.csv"
    )

    if not input_files:
        raise FileNotFoundError(
            f"No route feature files found in {DATA_DIR}"
        )

    print("=" * 70)
    print("ROUTERANKER - KMEANS EVALUATION")
    print("=" * 70)
    print(f"Datasets found: {len(input_files)}")
    print(f"Output folder: {OUTPUT_DIR}")

    all_metrics = []
    all_cluster_sizes = []
    all_assignments = []
    all_profiles = []
    status_rows = []

    for input_file in input_files:

        dataset_name = input_file.name.replace(
            "_route_features.csv", ""
        )

        print("\n" + "=" * 70)
        print(f"DATASET: {dataset_name}")
        print("=" * 70)

        try:
            df = pd.read_csv(input_file)
            original_route_count = len(df)

            required_columns = ["total_trips", "distinct_stops_served"]
            missing_columns = [
                col for col in required_columns if col not in df.columns
            ]

            if missing_columns:
                raise ValueError(
                    f"Missing columns for active-route filtering: {missing_columns}"
                )

            total_trips = pd.to_numeric(
                df["total_trips"], errors="coerce"
            )
            distinct_stops = pd.to_numeric(
                df["distinct_stops_served"], errors="coerce"
            )

            inactive_mask = (
                (total_trips == 0) & (distinct_stops == 0)
            )

            excluded_count = int(inactive_mask.sum())

            df = df.loc[~inactive_mask].copy().reset_index(drop=True)

            print(
                f"  Original routes: {original_route_count} | "
                f"Excluded inactive routes: {excluded_count} | "
                f"Active routes: {len(df)}"
            )

            if len(df) < 3:
                raise ValueError("Fewer than 3 routes.")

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
                    [f"row_{i}" for i in range(len(df))]
                )

            dataset_success = True
            config_results = []

            for config_name, features in FEATURE_CONFIGS.items():

                try:
                    result = evaluate_configuration(
                        dataset_name,
                        df,
                        route_ids,
                        config_name,
                        features,
                    )

                    all_metrics.extend(result["metrics"])
                    all_cluster_sizes.extend(
                        result["cluster_sizes"]
                    )
                    all_assignments.append(result["assignments"])
                    all_profiles.append(result["profiles"])

                    config_results.append({
                        "configuration": config_name,
                        "best_k": result["best_k"],
                        "best_silhouette": result["best_silhouette"],
                        "features_used": result["features_used"],
                        "status": "SUCCESS",
                        "error": "",
                    })

                except Exception as exc:
                    dataset_success = False
                    print(f"  FAILED ({config_name}): {exc}")

                    config_results.append({
                        "configuration": config_name,
                        "best_k": None,
                        "best_silhouette": None,
                        "features_used": "",
                        "status": "FAILED",
                        "error": str(exc),
                    })

            for item in config_results:
                status_rows.append({
                    "dataset": dataset_name,
                    "routes": len(df),
                    **item,
                })

        except Exception as exc:
            print(f"DATASET FAILED: {exc}")

            status_rows.append({
                "dataset": dataset_name,
                "routes": None,
                "configuration": "ALL",
                "best_k": None,
                "best_silhouette": None,
                "features_used": "",
                "status": "FAILED",
                "error": str(exc),
            })

    # Save evaluation metrics
    if all_metrics:
        pd.DataFrame(all_metrics).to_csv(
            OUTPUT_DIR / "kmeans_metrics.csv",
            index=False,
        )

    if all_cluster_sizes:
        pd.DataFrame(all_cluster_sizes).to_csv(
            OUTPUT_DIR / "kmeans_cluster_sizes.csv",
            index=False,
        )

    if all_assignments:
        pd.concat(all_assignments, ignore_index=True).to_csv(
            OUTPUT_DIR / "kmeans_selected_assignments.csv",
            index=False,
        )

    if all_profiles:
        pd.concat(all_profiles, ignore_index=True).to_csv(
            OUTPUT_DIR / "kmeans_selected_profiles.csv",
            index=False,
        )

    status_df = pd.DataFrame(status_rows)
    status_df.to_csv(
        OUTPUT_DIR / "kmeans_evaluation_summary.csv",
        index=False,
    )

    print("\n" + "=" * 70)
    print("KMEANS EVALUATION SUMMARY")
    print("=" * 70)

    if not status_df.empty:
        print(
            status_df[
                [
                    "dataset",
                    "configuration",
                    "best_k",
                    "best_silhouette",
                    "status",
                ]
            ].to_string(index=False)
        )

    print("\nEvaluation completed.")
    print(f"Datasets discovered: {len(input_files)}")
    print(f"Output folder: {OUTPUT_DIR}")
    print("Original clustering_results files were not modified.")


if __name__ == "__main__":
    main()
