"""
visualizer.py
Module for generating exploratory data analysis (EDA) visualizations using Matplotlib and Seaborn
for RouteRanker Week 1 inspection.
"""

from pathlib import Path
from typing import Dict
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np

# Set standard publication-ready styling
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 14,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 11,
    "figure.titlesize": 16,
})


def plot_table_sizes(summary_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot horizontal bar chart of GTFS table row counts on a log scale."""
    fig, ax = plt.subplots(figsize=(10, 5))
    
    # Sort for aesthetics
    df_sorted = summary_df.sort_values(by="Row Count", ascending=True)
    
    palette = sns.color_palette("crest", n_colors=len(df_sorted))
    bars = ax.barh(df_sorted["Table Name"], df_sorted["Row Count"], color=palette, edgecolor="#333333", height=0.6)
    
    ax.set_xscale("log")
    ax.set_xlabel("Number of Records (Logarithmic Scale)", fontweight="bold")
    ax.set_ylabel("GTFS Table", fontweight="bold")
    ax.set_title("RouteRanker: TGSRTC GTFS Dataset Table Sizes", fontweight="bold", pad=15)
    
    for bar in bars:
        width = bar.get_width()
        ax.text(width * 1.15, bar.get_y() + bar.get_height() / 2, f"{int(width):,}",
                ha="left", va="center", fontsize=10, fontweight="bold", color="#2c3e50")
        
    plt.tight_layout()
    out_path = Path(output_dir) / "01_dataset_table_sizes.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_top_routes_by_trips(trips_df: pd.DataFrame, routes_df: pd.DataFrame,
                             output_dir: str = "outputs/visualizations", top_n: int = 15) -> str:
    """Plot top N routes with highest scheduled trip frequency."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    trip_counts = trips_df["route_id"].value_counts().reset_index()
    trip_counts.columns = ["route_id", "trip_count"]
    
    merged = trip_counts.head(top_n).merge(routes_df, on="route_id", how="left")
    merged["display_name"] = "Route " + merged["route_long_name"].astype(str) + " (ID: " + merged["route_id"].astype(str) + ")"
    merged = merged.sort_values("trip_count", ascending=True)
    
    colors = sns.color_palette("flare", n_colors=top_n)
    bars = ax.barh(merged["display_name"], merged["trip_count"], color=colors, edgecolor="#2c3e50", height=0.65)
    
    ax.set_xlabel("Total Scheduled Trips in Feed", fontweight="bold")
    ax.set_ylabel("Transit Route", fontweight="bold")
    ax.set_title(f"Top {top_n} TGSRTC Bus Routes by Scheduled Frequency", fontweight="bold", pad=15)
    
    for bar in bars:
        width = bar.get_width()
        ax.text(width + max(merged["trip_count"]) * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{int(width):,}", ha="left", va="center", fontsize=9, fontweight="bold")
        
    plt.tight_layout()
    out_path = Path(output_dir) / "02_top_routes_by_trip_frequency.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_stops_per_trip_distribution(stop_times_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot distribution of stops served per trip."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    stops_per_trip = stop_times_df.groupby("trip_id").size()
    median_val = stops_per_trip.median()
    mean_val = stops_per_trip.mean()
    
    sns.histplot(stops_per_trip, bins=35, kde=True, color="#3b82f6", edgecolor="#1e3a8a", alpha=0.6, ax=ax)
    
    ax.axvline(mean_val, color="#ef4444", linestyle="--", linewidth=2, label=f"Mean: {mean_val:.1f} stops")
    ax.axvline(median_val, color="#10b981", linestyle="-", linewidth=2, label=f"Median: {median_val:.0f} stops")
    
    ax.set_xlabel("Number of Stops along Trip", fontweight="bold")
    ax.set_ylabel("Number of Trips", fontweight="bold")
    ax.set_title("Distribution of Stops per Bus Trip (TGSRTC Network)", fontweight="bold", pad=15)
    ax.legend(frameon=True, facecolor="white", edgecolor="#cccccc")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "03_stops_per_trip_distribution.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_top_busiest_stops(stop_times_df: pd.DataFrame, stops_df: pd.DataFrame,
                           output_dir: str = "outputs/visualizations", top_n: int = 15) -> str:
    """Plot top N bus stops / interchange hubs with highest scheduled departures."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    stop_counts = stop_times_df["stop_id"].value_counts().reset_index()
    stop_counts.columns = ["stop_id", "visit_count"]
    
    merged = stop_counts.head(top_n).merge(stops_df, on="stop_id", how="left")
    merged["display_name"] = merged["stop_name"].astype(str) + " (" + merged["stop_desc"].astype(str) + ")"
    # Truncate long descriptions if needed
    merged["display_name"] = merged["display_name"].apply(lambda s: s[:40] + "..." if len(s) > 40 else s)
    merged = merged.sort_values("visit_count", ascending=True)
    
    palette = sns.color_palette("viridis", n_colors=top_n)
    bars = ax.barh(merged["display_name"], merged["visit_count"], color=palette, edgecolor="#333333", height=0.65)
    
    ax.set_xlabel("Total Scheduled Bus Visits", fontweight="bold")
    ax.set_ylabel("Bus Stop / Interchange", fontweight="bold")
    ax.set_title(f"Top {top_n} Busiest Transit Hubs in Hyderabad (TGSRTC)", fontweight="bold", pad=15)
    
    for bar in bars:
        width = bar.get_width()
        ax.text(width + max(merged["visit_count"]) * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{int(width):,}", ha="left", va="center", fontsize=9, fontweight="bold")
        
    plt.tight_layout()
    out_path = Path(output_dir) / "04_top_busiest_bus_stops.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_spatial_distribution(stops_df: pd.DataFrame, output_dir: str = "outputs/visualizations") -> str:
    """Plot geographic scatter plot of Hyderabad bus stops."""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Filter valid coordinates within Hyderabad metropolitan area bounding box
    valid = stops_df.dropna(subset=["stop_lat", "stop_lon"])
    valid = valid[(valid["stop_lat"] >= 16.5) & (valid["stop_lat"] <= 18.2) &
                  (valid["stop_lon"] >= 77.8) & (valid["stop_lon"] <= 79.2)]
    
    scatter = ax.scatter(valid["stop_lon"], valid["stop_lat"], alpha=0.45, s=12, c="#2563eb", edgecolors="none")
    
    ax.set_xlabel("Longitude (°E)", fontweight="bold")
    ax.set_ylabel("Latitude (°N)", fontweight="bold")
    ax.set_title("Geographic Footprint of 5,028 TGSRTC Bus Stops (Hyderabad Region)", fontweight="bold", pad=15)
    
    # Add landmark points if they exist
    notable_stops = ["Charminar", "Secunderabad", "Mehdipatnam", "Koti", "Hitec City"]
    for name in notable_stops:
        match = valid[valid["stop_name"].str.contains(name, case=False, na=False)]
        if not match.empty:
            row = match.iloc[0]
            ax.plot(row["stop_lon"], row["stop_lat"], marker="*", color="#dc2626", markersize=12)
            ax.annotate(name, (row["stop_lon"] + 0.008, row["stop_lat"] + 0.005),
                        fontsize=10, fontweight="bold", color="#991b1b",
                        bbox=dict(boxstyle="round,pad=0.2", facecolor="#fef2f2", edgecolor="#ef4444", alpha=0.8))
            
    plt.tight_layout()
    out_path = Path(output_dir) / "05_spatial_distribution_stops.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def generate_all_visualizations(dataset: Dict[str, pd.DataFrame], summary_df: pd.DataFrame,
                                output_dir: str = "outputs/visualizations") -> Dict[str, str]:
    """Generate the full suite of exploratory visualizations for Week 1."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    generated = {}
    
    print("[VIZ] Generating 01_dataset_table_sizes.png...")
    generated["table_sizes"] = plot_table_sizes(summary_df, output_dir)
    
    if "trips" in dataset and "routes" in dataset:
        print("[VIZ] Generating 02_top_routes_by_trip_frequency.png...")
        generated["top_routes"] = plot_top_routes_by_trips(dataset["trips"], dataset["routes"], output_dir)
        
    if "stop_times" in dataset:
        print("[VIZ] Generating 03_stops_per_trip_distribution.png...")
        generated["stops_distribution"] = plot_stops_per_trip_distribution(dataset["stop_times"], output_dir)
        
    if "stop_times" in dataset and "stops" in dataset:
        print("[VIZ] Generating 04_top_busiest_bus_stops.png...")
        generated["busiest_stops"] = plot_top_busiest_stops(dataset["stop_times"], dataset["stops"], output_dir)
        
    if "stops" in dataset:
        print("[VIZ] Generating 05_spatial_distribution_stops.png...")
        generated["spatial_stops"] = plot_spatial_distribution(dataset["stops"], output_dir)
        
    print(f"[VIZ] All {len(generated)} charts generated successfully in {output_dir}/")
    return generated
