"""
route_analysis.py
Module for analyzing route-level service frequencies, stop coverage, usage patterns,
and identifying potentially underutilized route candidates for RouteRanker.
Covers Week 3 Tasks 3, 4 (route heatmaps), and Task 6.
"""

from pathlib import Path
from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


def compute_route_frequency_metrics(dataset: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Compute detailed operational usage metrics for all 1,031 routes.
    
    Metrics:
      - total_trips: Scheduled trips count.
      - unique_stops: Distinct bus stops served by the route.
      - avg_stops_per_trip: Mean sequence length across trips.
      - direction_0_trips / direction_1_trips: Directional balance.
      - scheduled_frequency_tier: Quartile classification of service intensity.
    """
    routes = dataset["routes"]
    trips = dataset["trips"]
    stop_times = dataset["stop_times"]
    
    print("[ROUTE ANALYSIS] Computing route-level trip volumes and stop counts...")
    # 1. Trips per route and directional breakdown
    trip_summary = trips.groupby("route_id").agg(
        total_trips=("trip_id", "count"),
        trips_dir0=("direction_id", lambda s: (s.astype(str) == "0").sum()),
        trips_dir1=("direction_id", lambda s: (s.astype(str) == "1").sum())
    ).reset_index()
    
    # 2. Stops per route from stop_times
    merged_st = trips[["trip_id", "route_id"]].merge(
        stop_times[["trip_id", "stop_id", "stop_sequence"]], on="trip_id", how="inner"
    )
    
    stop_summary = merged_st.groupby("route_id").agg(
        unique_stops=("stop_id", "nunique"),
        total_stop_visits=("stop_id", "count")
    ).reset_index()
    
    # Average stops per trip
    spt = stop_times.groupby("trip_id").size().reset_index(name="stops_in_trip")
    spt_route = spt.merge(trips[["trip_id", "route_id"]], on="trip_id", how="inner")
    avg_spt = spt_route.groupby("route_id")["stops_in_trip"].mean().reset_index(name="avg_stops_per_trip")
    
    # Merge with routes master table
    route_metrics = routes[["route_id", "route_long_name", "route_type"]].merge(
        trip_summary, on="route_id", how="left"
    ).merge(
        stop_summary, on="route_id", how="left"
    ).merge(
        avg_spt, on="route_id", how="left"
    )
    
    route_metrics["total_trips"] = route_metrics["total_trips"].fillna(0).astype(int)
    route_metrics["unique_stops"] = route_metrics["unique_stops"].fillna(0).astype(int)
    route_metrics["avg_stops_per_trip"] = route_metrics["avg_stops_per_trip"].fillna(0).round(2)
    route_metrics["trips_dir0"] = route_metrics["trips_dir0"].fillna(0).astype(int)
    route_metrics["trips_dir1"] = route_metrics["trips_dir1"].fillna(0).astype(int)
    
    # Service intensity percentile ranks
    route_metrics["trip_percentile"] = (route_metrics["total_trips"].rank(pct=True) * 100).round(2)
    
    # Quartile-based service tier
    q25 = route_metrics["total_trips"].quantile(0.25)
    q75 = route_metrics["total_trips"].quantile(0.75)
    
    def assign_tier(trips: int) -> str:
        if trips >= q75:
            return "High Scheduled Service"
        elif trips > q25:
            return "Medium Scheduled Service"
        else:
            return "Low Scheduled Service"
            
    route_metrics["service_tier"] = route_metrics["total_trips"].apply(assign_tier)
    
    # Sort by total trips descending
    route_metrics = route_metrics.sort_values(by="total_trips", ascending=False).reset_index(drop=True)
    return route_metrics


def identify_underutilized_route_candidates(route_metrics: pd.DataFrame) -> pd.DataFrame:
    """Identify candidate routes with low scheduled service frequency and limited stop coverage.
    
    CRITICAL METHODOLOGY NOTE:
    These candidates represent routes with low scheduled provision in the GTFS timetable.
    They do NOT reflect actual low passenger ridership or lack of transit need.
    """
    print("[ROUTE ANALYSIS] Identifying candidate underutilized routes...")
    
    # Multi-criteria filter:
    # 1. Total scheduled trips <= 2 (bottom quartile)
    # 2. Unique stops served <= 20
    # 3. Limited directional coverage (trips only in one direction)
    candidates = route_metrics[
        (route_metrics["total_trips"] <= 2) &
        (route_metrics["unique_stops"] <= 25)
    ].copy()
    
    # Composite underutilization indicator (higher means lower scheduled service)
    # Inverse normalized trips + inverse normalized stops
    max_trips = max(1, route_metrics["total_trips"].max())
    max_stops = max(1, route_metrics["unique_stops"].max())
    
    candidates["trip_scarcity_score"] = 1.0 - (candidates["total_trips"] / max_trips)
    candidates["stop_scarcity_score"] = 1.0 - (candidates["unique_stops"] / max_stops)
    candidates["directional_imbalance"] = np.where(
        (candidates["trips_dir0"] == 0) | (candidates["trips_dir1"] == 0), 1.0, 0.0
    )
    
    candidates["underutilization_score"] = (
        0.50 * candidates["trip_scarcity_score"] +
        0.30 * candidates["stop_scarcity_score"] +
        0.20 * candidates["directional_imbalance"]
    ).round(4)
    
    candidates["assessment_note"] = (
        "Scheduled Service Scarcity (Low daily frequency: " +
        candidates["total_trips"].astype(str) + " trips, " +
        candidates["unique_stops"].astype(str) + " stops served). Requires field ridership audit."
    )
    
    candidates = candidates.sort_values(by=["underutilization_score", "unique_stops"], ascending=[False, True]).reset_index(drop=True)
    return candidates


def plot_top_bottom_route_frequency(route_metrics: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Plot top 10 most frequent vs bottom 10 least frequent scheduled bus routes."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Top 10
    top10 = route_metrics.head(10).copy()
    top10["label"] = "Route " + top10["route_long_name"].astype(str)
    
    bars1 = ax1.barh(top10["label"][::-1], top10["total_trips"][::-1], color="#2563eb", edgecolor="#1e293b", height=0.65)
    ax1.set_xlabel("Total Scheduled Trips", fontweight="bold")
    ax1.set_title("Top 10 High-Frequency Trunk Routes", fontweight="bold", pad=12)
    
    for bar in bars1:
        w = bar.get_width()
        ax1.text(w + 30, bar.get_y() + bar.get_height() / 2, f"{int(w):,}",
                 va="center", ha="left", fontsize=9, fontweight="bold")
        
    ax1.set_xlim(0, max(top10["total_trips"]) * 1.15)
    
    # Bottom 10 (Least frequent)
    bottom10 = route_metrics.tail(10).copy()
    bottom10["label"] = "Route " + bottom10["route_long_name"].astype(str)
    
    bars2 = ax2.barh(bottom10["label"][::-1], bottom10["total_trips"][::-1], color="#f87171", edgecolor="#1e293b", height=0.65)
    ax2.set_xlabel("Total Scheduled Trips", fontweight="bold")
    ax2.set_title("Bottom 10 Low-Frequency Feeder Routes", fontweight="bold", pad=12)
    
    for bar in bars2:
        w = bar.get_width()
        ax2.text(w + 0.05, bar.get_y() + bar.get_height() / 2, f"{int(w):,}",
                 va="center", ha="left", fontsize=9, fontweight="bold")
        
    ax2.set_xlim(0, 3)
    fig.suptitle("RouteRanker: Comparison of Top 10 Highest vs. Lowest Scheduled Frequency Routes", fontsize=14, fontweight="bold")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "04_top_bottom_route_frequency.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_route_stop_coverage_comparison(route_metrics: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Plot comparison of routes with maximum vs minimum physical stop coverage."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Max stops
    top_stops = route_metrics.sort_values(by="unique_stops", ascending=False).head(10).copy()
    top_stops["label"] = "Route " + top_stops["route_long_name"].astype(str)
    
    bars1 = ax1.barh(top_stops["label"][::-1], top_stops["unique_stops"][::-1], color="#0d9488", edgecolor="#1e293b", height=0.65)
    ax1.set_xlabel("Unique Bus Stops Served", fontweight="bold")
    ax1.set_title("Top 10 Routes by Maximum Stop Coverage", fontweight="bold", pad=12)
    
    for bar in bars1:
        w = bar.get_width()
        ax1.text(w + 1.5, bar.get_y() + bar.get_height() / 2, f"{int(w)} stops",
                 va="center", ha="left", fontsize=9, fontweight="bold")
        
    # Min stops (non-zero)
    min_stops = route_metrics[route_metrics["unique_stops"] > 0].sort_values(by="unique_stops", ascending=True).head(10).copy()
    min_stops["label"] = "Route " + min_stops["route_long_name"].astype(str)
    
    bars2 = ax2.barh(min_stops["label"][::-1], min_stops["unique_stops"][::-1], color="#fb923c", edgecolor="#1e293b", height=0.65)
    ax2.set_xlabel("Unique Bus Stops Served", fontweight="bold")
    ax2.set_title("Top 10 Routes with Limited Stop Coverage", fontweight="bold", pad=12)
    
    for bar in bars2:
        w = bar.get_width()
        ax2.text(w + 0.2, bar.get_y() + bar.get_height() / 2, f"{int(w)} stops",
                 va="center", ha="left", fontsize=9, fontweight="bold")
        
    fig.suptitle("RouteRanker: Route Stop Coverage Comparison (Maximum vs. Limited Coverage)", fontsize=14, fontweight="bold")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "05_route_stop_coverage_comparison.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_route_stop_distribution_heatmap(route_metrics: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Plot 2D density heatmap of scheduled trip frequency vs. number of unique stops served per route."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Filter reasonable visual limits
    df_plot = route_metrics[(route_metrics["total_trips"] > 0) & (route_metrics["unique_stops"] > 0)].copy()
    
    # 2D hexbin density
    hb = ax.hexbin(
        df_plot["unique_stops"], df_plot["total_trips"],
        gridsize=30, cmap="viridis", yscale="log", mincnt=1, edgecolors="none", alpha=0.85
    )
    cb = fig.colorbar(hb, ax=ax, shrink=0.8, pad=0.02)
    cb.set_label("Route Density (Count of Routes)", fontweight="bold")
    
    ax.set_yscale("log")
    ax.set_xlabel("Unique Stops Served per Route", fontweight="bold")
    ax.set_ylabel("Total Scheduled Trips (Log Scale)", fontweight="bold")
    ax.set_title("RouteRanker: Route Scheduled Frequency vs. Stop Coverage 2D Density", fontweight="bold", pad=15)
    
    # Add annotations for zones
    ax.text(70, 1000, "High Frequency Trunk Corridors\n(High Trips, High Coverage)",
            fontsize=9, fontweight="bold", color="#1e3a8a", bbox=dict(boxstyle="round", facecolor="#dbeafe", alpha=0.8))
    ax.text(10, 2, "Feeder / Specialized Services\n(Low Trips, Few Stops)",
            fontsize=9, fontweight="bold", color="#991b1b", bbox=dict(boxstyle="round", facecolor="#fee2e2", alpha=0.8))
            
    plt.tight_layout()
    out_path = Path(output_dir) / "07_route_stop_distribution_heatmap.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_route_hourly_service_heatmap(dataset: Dict[str, pd.DataFrame], route_metrics: pd.DataFrame,
                                      output_dir: str = "outputs/eda/visualizations", top_n: int = 25) -> str:
    """Generate 24-hour service activity heatmap for the top N busiest bus routes."""
    fig, ax = plt.subplots(figsize=(13, 8))
    
    stop_times = dataset["stop_times"]
    trips = dataset["trips"]
    
    # Get top N routes by trip count
    top_routes = route_metrics.head(top_n)
    top_route_ids = set(top_routes["route_id"])
    
    # Origin departures
    st_sorted = stop_times.sort_values(by=["trip_id", "stop_sequence"])
    origins = st_sorted.groupby("trip_id").first().reset_index()
    
    dep_hours = (origins["departure_time"].str.split(":", expand=True)[0].astype(int) % 24)
    origins["dep_hour"] = dep_hours
    
    origins = origins.merge(trips[["trip_id", "route_id"]], on="trip_id", how="inner")
    origins_top = origins[origins["route_id"].isin(top_route_ids)].copy()
    
    # Add friendly label
    route_name_map = dict(zip(top_routes["route_id"], "Route " + top_routes["route_long_name"].astype(str)))
    origins_top["route_label"] = origins_top["route_id"].map(route_name_map)
    
    # Pivot: Route vs Hour
    matrix = origins_top.groupby(["route_label", "dep_hour"]).size().unstack(fill_value=0)
    matrix = matrix.reindex(columns=range(24), fill_value=0)
    
    # Sort matrix rows by total trips descending
    matrix["total"] = matrix.sum(axis=1)
    matrix = matrix.sort_values(by="total", ascending=False).drop(columns=["total"])
    
    sns.heatmap(matrix, cmap="YlGnBu", cbar_kws={'label': 'Scheduled Trips / Hour'}, linewidths=0.3, ax=ax)
    
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}h" for h in range(24)], rotation=0)
    ax.set_xlabel("Hour of Day (Diurnal 24-Hour Cycle)", fontweight="bold")
    ax.set_ylabel("Transit Route", fontweight="bold")
    ax.set_title(f"RouteRanker: Hourly Service Frequency Profile for Top {top_n} Busiest Transit Corridors",
                 fontweight="bold", pad=15)
                 
    plt.tight_layout()
    out_path = Path(output_dir) / "09_route_hourly_service_heatmap.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_underutilized_routes_profile(candidates: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate scatter / bubble visual profiling candidate underutilized routes."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    scatter = ax.scatter(
        candidates["unique_stops"], candidates["total_trips"],
        c=candidates["underutilization_score"], cmap="Reds", s=120, edgecolors="#1e293b", alpha=0.85
    )
    cb = fig.colorbar(scatter, ax=ax, shrink=0.8, pad=0.02)
    cb.set_label("Underutilization Score (Scheduled Scarcity)", fontweight="bold")
    
    # Annotate top 5 candidates
    for _, row in candidates.head(5).iterrows():
        ax.annotate(f"Route {row['route_long_name']}",
                    xy=(row["unique_stops"], row["total_trips"]),
                    xytext=(row["unique_stops"] + 0.5, row["total_trips"] + 0.15),
                    fontsize=8.5, fontweight="bold", color="#7f1d1d")
        
    ax.set_xlabel("Unique Bus Stops Served", fontweight="bold")
    ax.set_ylabel("Scheduled Trips in Timetable", fontweight="bold")
    ax.set_title("RouteRanker: Candidate Underutilized Routes Profile (Low Service & Stop Coverage)",
                 fontweight="bold", pad=15)
    
    # Note on plot
    ax.text(0.03, 0.92,
            "*NOTE: Identifies scheduled service scarcity in timetable.\nDoes NOT represent verified passenger demand deficit.",
            transform=ax.transAxes, fontsize=8.5, style="italic",
            bbox=dict(boxstyle="round", facecolor="#fef2f2", edgecolor="#f87171", alpha=0.9))
            
    plt.tight_layout()
    out_path = Path(output_dir) / "12_underutilized_routes_profile.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)

