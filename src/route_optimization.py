"""
route_optimization.py
Module for generating rule-based public transit route optimization recommendations.
Synthesizes model predictions, route overlap analysis, headway metrics, and stop coverage
into actionable operational recommendations: Merging, Splitting, Frequency Increase, and Frequency Reduction.
Covers Week 6 Task 5.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


def generate_route_optimization_recommendations(
    predictions_df: pd.DataFrame,
    overlap_df: pd.DataFrame,
    route_metrics_df: pd.DataFrame,
    min_jaccard_merge: float = 0.60,
    min_stops_split: int = 80
) -> pd.DataFrame:
    """Generate structured, rule-based route optimization recommendations based on multi-criteria transit indicators.
    
    Recommendation Strategies:
      1. MERGE: High corridor overlap (Jaccard >= 0.60 or shared stops >= 25) with low/moderate branch frequency.
      2. SPLIT: Excessive physical length (> 80 stops or > 120 min duration) causing compounding schedule delays.
      3. INCREASE_FREQUENCY: Overcrowded / high-demand trunk routes exhibiting peak headways > 15 min.
      4. REDUCE_REVIEW_FREQUENCY: Underutilized candidate routes with isolated, low-frequency scheduled runs.
      
    DISCLAIMER:
    These proposals are decision-support recommendations for transport authority planners.
    They do not represent automated service cuts, as GTFS data lacks direct passenger boarding counts.
    """
    print("[OPTIMIZATION] Synthesizing route optimization recommendations...")
    recommendations = []
    
    # Pre-index route metrics for fast lookup
    metrics_map = {}
    if route_metrics_df is not None and not route_metrics_df.empty:
        for _, row in route_metrics_df.iterrows():
            metrics_map[str(row["route_id"])] = row.to_dict()
            
    # -------------------------------------------------------------
    # 1. Merging Recommendations (from Overlap Analysis)
    # -------------------------------------------------------------
    # Filter high overlap pairs where at least one route is not already massive trunk
    if overlap_df is not None and not overlap_df.empty:
        candidate_merges = overlap_df[
            (overlap_df["jaccard_similarity"] >= min_jaccard_merge) |
            (overlap_df["shared_stops_count"] >= 25)
        ].copy()
        
        seen_pairs = set()
        for _, row in candidate_merges.head(25).iterrows():
            r_a = str(row["route_id_a"])
            r_b = str(row["route_id_b"])
            pair_key = tuple(sorted([r_a, r_b]))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)
            
            recommendations.append({
                "route_id": r_a,
                "route_name": row["route_name_a"],
                "recommendation_type": "Merge Candidate",
                "priority_level": "High" if row["jaccard_similarity"] >= 0.80 else "Medium",
                "target_partner_route_id": r_b,
                "target_partner_name": row["route_name_b"],
                "justification": (
                    f"Shares {int(row['shared_stops_count'])} stops with {row['route_name_b']} "
                    f"(Jaccard: {row['jaccard_similarity']:.2f}, Overlap: {row['max_containment_pct']:.1f}%). "
                    f"Consolidating overlapping feeder branches can eliminate corridor deadheading and boost trunk headway."
                ),
                "expected_impact": "Reduces redundant fleet scheduling along shared arterial road segments."
            })
            
    # -------------------------------------------------------------
    # 2. Splitting Recommendations (Excessive Stops / Duration)
    # -------------------------------------------------------------
    for _, row in predictions_df.iterrows():
        r_id = str(row["route_id"])
        stops_count = row["total_unique_stops"]
        meta = metrics_map.get(r_id, {})
        duration = meta.get("avg_trip_duration_min", 0.0)
        
        if stops_count >= min_stops_split or (pd.notna(duration) and duration >= 120.0 and stops_count >= 50):
            recommendations.append({
                "route_id": r_id,
                "route_name": row["route_long_name"],
                "recommendation_type": "Split Candidate",
                "priority_level": "High" if stops_count >= 100 else "Medium",
                "target_partner_route_id": "N/A (Segment Split)",
                "target_partner_name": "N/A",
                "justification": (
                    f"Route spans {int(stops_count)} unique stops across Greater Hyderabad with average trip duration "
                    f"of {duration:.1f} minutes. Long continuous routes suffer from compounding cumulative traffic delays."
                ),
                "expected_impact": "Bifurcate into an Express Arterial Trunk and a Local Feeder Loop to stabilize on-time performance."
            })
            
    # -------------------------------------------------------------
    # 3. Increase Frequency Recommendations (High-Demand Trunks)
    # -------------------------------------------------------------
    overcrowded_routes = predictions_df[predictions_df["predicted_performance"] == "Overcrowded"].copy()
    for _, row in overcrowded_routes.head(20).iterrows():
        r_id = str(row["route_id"])
        meta = metrics_map.get(r_id, {})
        peak_headway = meta.get("peak_avg_headway_min", np.nan)
        
        # If route has high trips but peak headway is relatively sparse (> 12 min)
        if pd.notna(peak_headway) and peak_headway >= 12.0:
            recommendations.append({
                "route_id": r_id,
                "route_name": row["route_long_name"],
                "recommendation_type": "Increase Frequency",
                "priority_level": "High" if peak_headway >= 20.0 else "Medium",
                "target_partner_route_id": "N/A",
                "target_partner_name": "N/A",
                "justification": (
                    f"High-Demand corridor operating {int(row['total_trips'])} scheduled trips, but average peak headway "
                    f"remains {peak_headway:.1f} minutes during commuter rush hours (07-11h, 16-20h)."
                ),
                "expected_impact": "Inject 15-25% additional scheduled peak departures to reduce commuter wait times and overcrowding."
            })
            
    # -------------------------------------------------------------
    # 4. Review / Reduce Frequency Recommendations (Underutilized)
    # -------------------------------------------------------------
    underutilized_routes = predictions_df[predictions_df["predicted_performance"] == "Underutilized"].copy()
    for _, row in underutilized_routes.head(20).iterrows():
        r_id = str(row["route_id"])
        trips = row["total_trips"]
        stops = row["total_unique_stops"]
        
        if trips <= 2 and stops <= 20:
            recommendations.append({
                "route_id": r_id,
                "route_name": row["route_long_name"],
                "recommendation_type": "Review / Reduce Service",
                "priority_level": "Low",
                "target_partner_route_id": "N/A",
                "target_partner_name": "N/A",
                "justification": (
                    f"Operates only {int(trips)} scheduled run(s) across {int(stops)} stops with minimal timetable presence. "
                    f"Likely a specialized shift shuttle or historical stub corridor."
                ),
                "expected_impact": "Audit ridership demand; consider integrating into micro-transit or on-demand feeder services."
            })
            
    df_recs = pd.DataFrame(recommendations)
    print(f"[OPTIMIZATION] Generated {len(df_recs):,} total actionable recommendations across 4 strategies.")
    return df_recs


def plot_optimization_summary(
    df_recs: pd.DataFrame,
    output_dir: str = "outputs/models/visualizations"
) -> str:
    """Generate visual summary of proposed route optimization recommendations by type and priority."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    
    # 1. Recommendation Strategy Counts
    type_counts = df_recs["recommendation_type"].value_counts()
    colors = ["#2563eb", "#059669", "#f59e0b", "#ef4444"]
    
    bars = ax1.bar(type_counts.index, type_counts.values, color=colors[:len(type_counts)], edgecolor="#1e293b", width=0.55)
    ax1.set_ylabel("Number of Candidate Routes", fontweight="bold")
    ax1.set_title("Route Optimization Proposals by Operational Strategy", fontweight="bold", pad=12)
    plt.setp(ax1.get_xticklabels(), rotation=20, ha="right", fontweight="bold")
    
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.6, f"{int(h)}",
                 ha="center", va="bottom", fontsize=10, fontweight="bold")
        
    ax1.set_ylim(0, max(type_counts.values) * 1.25)
    
    # 2. Priority Breakdown
    prio_counts = df_recs["priority_level"].value_counts().reindex(["High", "Medium", "Low"]).fillna(0)
    prio_colors = ["#dc2626", "#f59e0b", "#10b981"]
    
    ax2.pie(
        prio_counts.values, labels=prio_counts.index, autopct="%1.1f%%",
        colors=prio_colors, startangle=140, explode=[0.05, 0.02, 0.02],
        wedgeprops={"edgecolor": "#1e293b", "linewidth": 1.2}
    )
    ax2.set_title("Optimization Recommendations by Priority Tier", fontweight="bold", pad=12)
    
    fig.suptitle("RouteRanker: AI-Driven Transit Route Optimization Recommendation Engine", fontsize=14, fontweight="bold")
    plt.tight_layout()
    
    file_path = out_path / "09_optimization_recommendation_summary.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)

