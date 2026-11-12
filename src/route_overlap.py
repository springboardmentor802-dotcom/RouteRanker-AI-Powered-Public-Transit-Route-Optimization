"""
route_overlap.py
Module for detecting and analyzing overlapping transit routes based on shared bus stops.
Implements Jaccard similarity, asymmetric containment overlap, and corridor redundancy analysis.
Covers Week 3 Task 5.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


def compute_route_stop_sets(dataset: Dict[str, pd.DataFrame]) -> Dict[str, set]:
    """Extract the set of unique physical stop IDs served by each route."""
    trips = dataset["trips"]
    stop_times = dataset["stop_times"]
    
    merged = trips[["trip_id", "route_id"]].merge(
        stop_times[["trip_id", "stop_id"]], on="trip_id", how="inner"
    )
    
    route_stops = merged.groupby("route_id")["stop_id"].unique().to_dict()
    return {r_id: set(stops) for r_id, stops in route_stops.items()}


def compute_pairwise_route_overlap(
    dataset: Dict[str, pd.DataFrame],
    min_trips_threshold: int = 5,
    top_n_matrix: int = 25
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute pairwise stop overlap and Jaccard similarity across bus routes.
    
    Formulas:
      - Jaccard Similarity: J(A, B) = |A ∩ B| / |A ∪ B|
      - Overlap A in B: |A ∩ B| / |A|
      - Overlap B in A: |A ∩ B| / |B|
      
    Args:
      dataset: GTFS dataset dictionary.
      min_trips_threshold: Minimum trips for a route to be evaluated in pairwise scan (filters out inactive routes).
      top_n_matrix: Number of top active routes included in the square overlap matrix for heatmap visualization.
      
    Returns:
      Tuple of (all_overlap_pairs_df, top_matrix_df, high_overlap_pairs_df).
    """
    print("[OVERLAP] Extracting route stop sets...")
    route_stops = compute_route_stop_sets(dataset)
    routes_df = dataset["routes"].set_index("route_id")["route_long_name"].to_dict()
    trips_df = dataset["trips"]
    
    # Filter routes with at least min_trips_threshold
    trip_counts = trips_df.groupby("route_id").size().to_dict()
    active_routes = [r for r, count in trip_counts.items() if count >= min_trips_threshold and r in route_stops]
    print(f"[OVERLAP] Analyzing stop overlap across {len(active_routes):,} active routes...")
    
    pairs = []
    # Evaluate pairwise intersections
    for i in range(len(active_routes)):
        r_a = active_routes[i]
        stops_a = route_stops[r_a]
        len_a = len(stops_a)
        if len_a == 0:
            continue
            
        for j in range(i + 1, len(active_routes)):
            r_b = active_routes[j]
            stops_b = route_stops[r_b]
            len_b = len(stops_b)
            if len_b == 0:
                continue
                
            intersection = stops_a.intersection(stops_b)
            n_shared = len(intersection)
            
            if n_shared > 0:
                union_size = len(stops_a.union(stops_b))
                jaccard = round(n_shared / union_size, 4)
                overlap_a_pct = round((n_shared / len_a) * 100, 2)
                overlap_b_pct = round((n_shared / len_b) * 100, 2)
                
                pairs.append({
                    "route_id_a": r_a,
                    "route_name_a": str(routes_df.get(r_a, r_a)),
                    "route_id_b": r_b,
                    "route_name_b": str(routes_df.get(r_b, r_b)),
                    "shared_stops_count": n_shared,
                    "stops_route_a": len_a,
                    "stops_route_b": len_b,
                    "jaccard_similarity": jaccard,
                    "overlap_pct_a": overlap_a_pct,
                    "overlap_pct_b": overlap_b_pct,
                    "max_containment_pct": max(overlap_a_pct, overlap_b_pct),
                    "trips_route_a": trip_counts.get(r_a, 0),
                    "trips_route_b": trip_counts.get(r_b, 0)
                })
                
    overlap_df = pd.DataFrame(pairs)
    if not overlap_df.empty:
        overlap_df = overlap_df.sort_values(by=["jaccard_similarity", "shared_stops_count"], ascending=[False, False]).reset_index(drop=True)
        high_overlap = overlap_df[
            (overlap_df["jaccard_similarity"] >= 0.40) | (overlap_df["shared_stops_count"] >= 15)
        ].copy()
    else:
        high_overlap = pd.DataFrame()
        
    print(f"[OVERLAP] Computed {len(overlap_df):,} overlapping route pairs ({len(high_overlap):,} high overlap).")
    
    # Build square matrix for top N routes by trip frequency
    top_routes = sorted(active_routes, key=lambda r: trip_counts.get(r, 0), reverse=True)[:top_n_matrix]
    top_labels = [f"Route {routes_df.get(r, r)}" for r in top_routes]
    
    matrix = np.zeros((top_n_matrix, top_n_matrix))
    for idx_a, r_a in enumerate(top_routes):
        s_a = route_stops[r_a]
        for idx_b, r_b in enumerate(top_routes):
            if idx_a == idx_b:
                matrix[idx_a, idx_b] = 1.0
            else:
                s_b = route_stops[r_b]
                inter = len(s_a.intersection(s_b))
                union = len(s_a.union(s_b))
                matrix[idx_a, idx_b] = inter / union if union > 0 else 0.0
                
    matrix_df = pd.DataFrame(matrix, index=top_labels, columns=top_labels)
    return overlap_df, matrix_df, high_overlap


def plot_route_overlap_heatmap(matrix_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Plot symmetric Jaccard similarity matrix heatmap for top transit corridors."""
    fig, ax = plt.subplots(figsize=(13, 11))
    
    sns.heatmap(
        matrix_df, cmap="mako_r", vmin=0.0, vmax=1.0,
        cbar_kws={'label': 'Jaccard Stop Similarity Index (0.0 to 1.0)'},
        linewidths=0.3, linecolor="#cbd5e1", ax=ax
    )
    
    ax.set_title(
        f"RouteRanker: Route Stop Overlap Similarity Matrix (Top {len(matrix_df)} High-Frequency Routes)",
        fontweight="bold", pad=15
    )
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "10_route_overlap_heatmap.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_route_overlap_distribution(overlap_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Plot distribution of Jaccard similarity indices and shared stop counts."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    # 1. Jaccard Index Distribution
    sns.histplot(overlap_df["jaccard_similarity"], bins=30, kde=True, color="#0284c7", edgecolor="#0369a1", ax=ax1)
    mean_jaccard = overlap_df["jaccard_similarity"].mean()
    median_jaccard = overlap_df["jaccard_similarity"].median()
    
    ax1.axvline(mean_jaccard, color="#dc2626", linestyle="--", linewidth=1.5, label=f"Mean Jaccard: {mean_jaccard:.3f}")
    ax1.axvline(median_jaccard, color="#16a34a", linestyle="-", linewidth=1.5, label=f"Median Jaccard: {median_jaccard:.3f}")
    
    ax1.set_xlabel("Jaccard Similarity Index (|A ∩ B| / |A ∪ B|)", fontweight="bold")
    ax1.set_ylabel("Pair Count", fontweight="bold")
    ax1.set_title("Distribution of Route Pairwise Jaccard Similarity", fontweight="bold", pad=12)
    ax1.legend(loc="upper right", frameon=True)
    
    # 2. Shared Stop Count Distribution
    sns.histplot(overlap_df["shared_stops_count"], bins=30, kde=True, color="#8b5cf6", edgecolor="#6d28d9", ax=ax2)
    mean_shared = overlap_df["shared_stops_count"].mean()
    median_shared = overlap_df["shared_stops_count"].median()
    
    ax2.axvline(mean_shared, color="#dc2626", linestyle="--", linewidth=1.5, label=f"Mean Shared: {mean_shared:.1f} stops")
    ax2.axvline(median_shared, color="#16a34a", linestyle="-", linewidth=1.5, label=f"Median Shared: {median_shared:.0f} stops")
    
    ax2.set_xlabel("Number of Shared Bus Stops", fontweight="bold")
    ax2.set_ylabel("Pair Count", fontweight="bold")
    ax2.set_title("Distribution of Co-Served Physical Stops", fontweight="bold", pad=12)
    ax2.legend(loc="upper right", frameon=True)
    
    fig.suptitle("RouteRanker: Pairwise Stop Overlap Analysis across Overlapping Routes", fontsize=14, fontweight="bold")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "11_route_overlap_distribution.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)

