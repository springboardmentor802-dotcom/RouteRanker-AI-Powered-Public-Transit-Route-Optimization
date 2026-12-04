"""
clustering_models.py
Module for unsupervised clustering of transit routes using K-Means and DBSCAN.
Includes optimal K hyperparameter selection (Elbow Method & Silhouette Score),
cluster profiling (High-, Moderate-, and Low-Utilization archetypes),
outlier detection, and publication-ready cluster visualizations.
Covers Week 5 Task 1 and Evaluation.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import json
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans, DBSCAN
from sklearn.metrics import silhouette_score, davies_bouldin_score
from sklearn.decomposition import PCA


FEATURE_COLS = [
    "total_trips",
    "total_unique_stops",
    "average_stops_per_trip",
    "scheduled_service_frequency",
    "operating_span_hours",
    "morning_service_count",
    "afternoon_service_count",
    "evening_service_count",
    "route_coverage_km",
    "peak_service_ratio",
    "direction_balance_ratio"
]


def evaluate_kmeans_range(
    X: np.ndarray,
    k_range: range = range(2, 11),
    random_state: int = 42
) -> Dict[str, List[float]]:
    """Evaluate K-Means across a range of clusters using Inertia, Silhouette Score, and Davies-Bouldin Index."""
    print(f"[CLUSTERING] Evaluating K-Means for K in {list(k_range)}...")
    inertias = []
    silhouettes = []
    davies_bouldin_indices = []
    
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=random_state, n_init=15)
        labels = km.fit_predict(X)
        inertias.append(float(km.inertia_))
        silhouettes.append(float(silhouette_score(X, labels)))
        davies_bouldin_indices.append(float(davies_bouldin_score(X, labels)))
        
    return {
        "k_values": list(k_range),
        "inertias": inertias,
        "silhouette_scores": silhouettes,
        "davies_bouldin_indices": davies_bouldin_indices
    }


def train_kmeans_model(
    X_train: np.ndarray,
    n_clusters: int = 3,
    random_state: int = 42
) -> Tuple[KMeans, np.ndarray, Dict[str, float]]:
    """Train optimal K-Means clustering model and compute evaluation metrics."""
    print(f"[CLUSTERING] Training K-Means model with K={n_clusters} clusters...")
    km = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=20)
    labels = km.fit_predict(X_train)
    
    metrics = {
        "inertia": float(km.inertia_),
        "silhouette_score": round(float(silhouette_score(X_train, labels)), 4),
        "davies_bouldin_score": round(float(davies_bouldin_score(X_train, labels)), 4),
        "n_clusters": n_clusters
    }
    print(f"[CLUSTERING] K-Means (K={n_clusters}) -> Silhouette: {metrics['silhouette_score']}, DB Index: {metrics['davies_bouldin_score']}, Inertia: {metrics['inertia']:.1f}")
    return km, labels, metrics


def assign_cluster_archetypes(
    df: pd.DataFrame,
    labels: np.ndarray
) -> Tuple[pd.Series, Dict[int, str]]:
    """Assign domain archetypes (High-, Moderate-, and Low-Utilization) based on scheduled trip intensity."""
    temp_df = df.copy()
    temp_df["cluster"] = labels
    
    # Calculate mean trips per cluster to order them
    cluster_means = temp_df.groupby("cluster")["total_trips"].mean().sort_values()
    ordered_clusters = list(cluster_means.index)
    
    cluster_mapping = {}
    if len(ordered_clusters) == 3:
        cluster_mapping[ordered_clusters[0]] = "Low-Utilization (Feeder / Rural)"
        cluster_mapping[ordered_clusters[1]] = "Moderate-Utilization (Radial / Balanced)"
        cluster_mapping[ordered_clusters[2]] = "High-Utilization (Arterial Trunk)"
    else:
        for idx, c in enumerate(ordered_clusters):
            cluster_mapping[c] = f"Cluster {c} (Mean Trips Rank {idx+1})"
            
    named_clusters = pd.Series(labels).map(cluster_mapping)
    return named_clusters, cluster_mapping


def train_dbscan_model(
    X_train: np.ndarray,
    eps: float = 1.35,
    min_samples: int = 5
) -> Tuple[DBSCAN, np.ndarray, Dict[str, Any]]:
    """Train DBSCAN clustering model to uncover dense route topologies and isolate outliers/noise."""
    print(f"[CLUSTERING] Training DBSCAN (eps={eps}, min_samples={min_samples})...")
    db = DBSCAN(eps=eps, min_samples=min_samples)
    labels = db.fit_predict(X_train)
    
    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise = int((labels == -1).sum())
    noise_pct = round((n_noise / len(labels)) * 100, 2)
    
    # Evaluate on non-noise points if at least 2 clusters exist
    valid_mask = labels != -1
    if n_clusters >= 2 and valid_mask.sum() > n_clusters:
        sil = round(float(silhouette_score(X_train[valid_mask], labels[valid_mask])), 4)
        db_score = round(float(davies_bouldin_score(X_train[valid_mask], labels[valid_mask])), 4)
    else:
        sil = -1.0
        db_score = -1.0
        
    metrics = {
        "eps": eps,
        "min_samples": min_samples,
        "n_clusters": n_clusters,
        "n_noise_points": n_noise,
        "noise_percentage": noise_pct,
        "silhouette_score_non_noise": sil,
        "davies_bouldin_score_non_noise": db_score
    }
    print(f"[CLUSTERING] DBSCAN -> {n_clusters} dense clusters discovered, {n_noise} noise/outlier routes ({noise_pct}%).")
    return db, labels, metrics


# =====================================================================
# Visualizations
# =====================================================================

def plot_kmeans_elbow_silhouette(
    eval_results: Dict[str, List[float]],
    output_dir: str = "outputs/models/visualizations"
) -> str:
    """Plot Elbow Inertia and Silhouette Score curves across K=2..10."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    k_vals = eval_results["k_values"]
    inertias = eval_results["inertias"]
    silhouettes = eval_results["silhouette_scores"]
    
    # 1. Elbow Method (Inertia)
    ax1.plot(k_vals, inertias, color="#2563eb", marker="o", markersize=7, linewidth=2.2)
    ax1.axvline(3, color="#dc2626", linestyle="--", linewidth=1.5, label="Optimal Elbow (K=3)")
    ax1.set_xlabel("Number of Clusters (K)", fontweight="bold")
    ax1.set_ylabel("Inertia (Within-Cluster Sum of Squares)", fontweight="bold")
    ax1.set_title("K-Means Elbow Method for Optimal K", fontweight="bold", pad=12)
    ax1.set_xticks(k_vals)
    ax1.legend(loc="upper right", frameon=True)
    
    # 2. Silhouette Score
    ax2.plot(k_vals, silhouettes, color="#059669", marker="s", markersize=7, linewidth=2.2)
    max_k = k_vals[np.argmax(silhouettes)]
    ax2.axvline(max_k, color="#dc2626", linestyle="--", linewidth=1.5,
                label=f"Peak Silhouette (K={max_k}: {max(silhouettes):.3f})")
    ax2.axvline(3, color="#2563eb", linestyle=":", linewidth=1.5,
                label=f"Domain Operational K=3 ({silhouettes[k_vals.index(3)]:.3f})")
    ax2.set_xlabel("Number of Clusters (K)", fontweight="bold")
    ax2.set_ylabel("Silhouette Score (Cohesion & Separation)", fontweight="bold")
    ax2.set_title("K-Means Silhouette Score Analysis", fontweight="bold", pad=12)
    ax2.set_xticks(k_vals)
    ax2.legend(loc="upper right", frameon=True)
    
    fig.suptitle("RouteRanker: Optimal K Hyperparameter Selection for Transit Route Clustering", fontsize=14, fontweight="bold")
    plt.tight_layout()
    
    file_path = out_path / "01_kmeans_elbow_silhouette.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)


def plot_kmeans_clusters_pca(
    X_scaled: np.ndarray,
    cluster_labels: np.ndarray,
    cluster_names: pd.Series,
    output_dir: str = "outputs/models/visualizations",
    random_state: int = 42
) -> str:
    """Project high-dimensional route features onto 2D PCA space and visualize K-Means clusters."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    pca = PCA(n_components=2, random_state=random_state)
    coords = pca.fit_transform(X_scaled)
    var_exp = pca.explained_variance_ratio_ * 100
    
    plot_df = pd.DataFrame({
        "PCA1": coords[:, 0],
        "PCA2": coords[:, 1],
        "Archetype": cluster_names.values
    })
    
    fig, ax = plt.subplots(figsize=(11, 7))
    palette = {
        "High-Utilization (Arterial Trunk)": "#dc2626",
        "Moderate-Utilization (Radial / Balanced)": "#2563eb",
        "Low-Utilization (Feeder / Rural)": "#10b981"
    }
    
    sns.scatterplot(
        data=plot_df, x="PCA1", y="PCA2", hue="Archetype",
        palette=palette, style="Archetype", s=65, alpha=0.85, edgecolor="#1e293b", ax=ax
    )
    
    ax.set_xlabel(f"Principal Component 1 ({var_exp[0]:.1f}% Variance Explained)", fontweight="bold")
    ax.set_ylabel(f"Principal Component 2 ({var_exp[1]:.1f}% Variance Explained)", fontweight="bold")
    ax.set_title("RouteRanker: 2D PCA Projection of K-Means Transit Route Clusters (K=3)", fontweight="bold", pad=15)
    ax.legend(title="Route Archetype", loc="upper right", frameon=True, fontsize=10)
    
    plt.tight_layout()
    file_path = out_path / "02_kmeans_cluster_projection.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)


def plot_dbscan_clusters_pca(
    X_scaled: np.ndarray,
    dbscan_labels: np.ndarray,
    output_dir: str = "outputs/models/visualizations",
    random_state: int = 42
) -> str:
    """Visualize DBSCAN dense clusters and highlight isolated outlier / noise routes."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    pca = PCA(n_components=2, random_state=random_state)
    coords = pca.fit_transform(X_scaled)
    var_exp = pca.explained_variance_ratio_ * 100
    
    label_names = []
    for lbl in dbscan_labels:
        if lbl == -1:
            label_names.append("Noise / Outlier Route")
        else:
            label_names.append(f"Dense Cluster {lbl + 1}")
            
    plot_df = pd.DataFrame({
        "PCA1": coords[:, 0],
        "PCA2": coords[:, 1],
        "Cluster": label_names,
        "is_noise": dbscan_labels == -1
    })
    
    fig, ax = plt.subplots(figsize=(11, 7))
    
    # Plot core clusters
    non_noise = plot_df[~plot_df["is_noise"]]
    noise = plot_df[plot_df["is_noise"]]
    
    sns.scatterplot(
        data=non_noise, x="PCA1", y="PCA2", hue="Cluster",
        palette="tab10", s=60, alpha=0.85, edgecolor="#1e293b", ax=ax
    )
    
    # Plot noise points prominently
    if len(noise) > 0:
        ax.scatter(
            noise["PCA1"], noise["PCA2"],
            c="#ef4444", marker="x", s=70, linewidths=1.8,
            label=f"Outliers / Noise Routes (N={len(noise)})"
        )
        
    ax.set_xlabel(f"Principal Component 1 ({var_exp[0]:.1f}% Variance Explained)", fontweight="bold")
    ax.set_ylabel(f"Principal Component 2 ({var_exp[1]:.1f}% Variance Explained)", fontweight="bold")
    ax.set_title("RouteRanker: DBSCAN Density-Based Route Clustering & Outlier Detection", fontweight="bold", pad=15)
    ax.legend(title="Cluster Classification", loc="upper right", frameon=True, fontsize=9.5)
    
    plt.tight_layout()
    file_path = out_path / "03_dbscan_cluster_projection.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)

