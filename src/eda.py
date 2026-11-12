"""
eda.py
Module for Exploratory Data Analysis (EDA) of the RouteRanker TGSRTC GTFS dataset.
Covers Week 3 Tasks 1, 2, and initial EDA visualization generation.
"""

from pathlib import Path
from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


def parse_gtfs_departure_hours(departure_series: pd.Series) -> Tuple[pd.Series, pd.Series]:
    """Parse GTFS 'HH:MM:SS' strings into both continuous raw hours and 24-hour diurnal hours.
    
    GTFS times can exceed 24:00:00 (e.g. 25:30:00 represents 1:30 AM next day).
    We extract:
      1. raw_hour: continuous integer hour (e.g. 25)
      2. diurnal_hour: hour mapped into standard 24-hour diurnal cycle (0-23) via modulo 24.
    """
    time_split = departure_series.str.split(":", expand=True).astype(int)
    raw_hours = time_split[0]
    minutes = time_split[1]
    
    # Calculate fractional continuous hours
    continuous_hours = raw_hours + minutes / 60.0
    diurnal_hours = (raw_hours % 24).astype(int)
    
    return raw_hours, diurnal_hours


def analyze_dataset_overview(dataset: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """Compute high-level statistical inventory and quality metrics across all tables."""
    routes = dataset.get("routes", pd.DataFrame())
    trips = dataset.get("trips", pd.DataFrame())
    stops = dataset.get("stops", pd.DataFrame())
    stop_times = dataset.get("stop_times", pd.DataFrame())
    calendar = dataset.get("calendar", pd.DataFrame())
    
    # Trips per route
    tpr = trips.groupby("route_id").size() if not trips.empty else pd.Series([0])
    
    # Stops per trip
    spt = stop_times.groupby("trip_id").size() if not stop_times.empty else pd.Series([0])
    
    # Stops per route
    if not trips.empty and not stop_times.empty:
        merged_ts = trips[["trip_id", "route_id"]].merge(
            stop_times[["trip_id", "stop_id"]], on="trip_id", how="inner"
        )
        stops_per_route = merged_ts.groupby("route_id")["stop_id"].nunique()
    else:
        stops_per_route = pd.Series([0])
        
    stats = {
        "num_routes": len(routes),
        "num_trips": len(trips),
        "num_stops": len(stops),
        "num_stop_times": len(stop_times),
        "trips_per_route": {
            "min": int(tpr.min()),
            "mean": round(float(tpr.mean()), 2),
            "median": float(tpr.median()),
            "std": round(float(tpr.std()), 2),
            "max": int(tpr.max()),
            "q25": float(tpr.quantile(0.25)),
            "q75": float(tpr.quantile(0.75))
        },
        "stops_per_trip": {
            "min": int(spt.min()),
            "mean": round(float(spt.mean()), 2),
            "median": float(spt.median()),
            "max": int(spt.max())
        },
        "stops_per_route": {
            "min": int(stops_per_route.min()),
            "mean": round(float(stops_per_route.mean()), 2),
            "median": float(stops_per_route.median()),
            "max": int(stops_per_route.max())
        },
        "calendar_patterns": {
            "service_ids": calendar["service_id"].tolist() if not calendar.empty else [],
            "days_active": "Monday-Sunday (All 7 Days Active)" if not calendar.empty and (calendar.iloc[0][['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']] == 1).all() else "Custom"
        }
    }
    return stats


def analyze_hourly_service_windows(dataset: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Analyze trip origin departure timestamps to uncover diurnal service activity windows.
    
    Classifies hours into operational periods:
      - Early Morning: 04:00 - 06:59
      - Morning Peak: 07:00 - 10:59
      - Midday / Afternoon: 11:00 - 15:59
      - Evening Peak: 16:00 - 19:59
      - Night / Low Service: 20:00 - 03:59
    """
    stop_times = dataset["stop_times"]
    trips = dataset["trips"]
    
    print("[EDA] Computing trip origin departures across 44,892 trips...")
    st_sorted = stop_times.sort_values(by=["trip_id", "stop_sequence"])
    origin_departures = st_sorted.groupby("trip_id").first().reset_index()
    
    raw_hours, diurnal_hours = parse_gtfs_departure_hours(origin_departures["departure_time"])
    origin_departures["raw_dep_hour"] = raw_hours
    origin_departures["dep_hour"] = diurnal_hours
    
    # Merge route_id
    origin_departures = origin_departures.merge(trips[["trip_id", "route_id"]], on="trip_id", how="left")
    
    # Hourly frequency table (0 to 23)
    hourly_counts = origin_departures["dep_hour"].value_counts().reindex(range(24), fill_value=0).sort_index()
    
    hourly_df = pd.DataFrame({
        "hour_of_day": range(24),
        "trip_count": hourly_counts.values,
        "percentage": (hourly_counts.values / len(origin_departures) * 100).round(2)
    })
    
    # Assign service period labels
    def classify_period(h: int) -> str:
        if 4 <= h <= 6:
            return "Early Morning"
        elif 7 <= h <= 10:
            return "Morning Peak"
        elif 11 <= h <= 15:
            return "Midday / Afternoon"
        elif 16 <= h <= 19:
            return "Evening Peak"
        else:
            return "Night / Low Activity"
            
    hourly_df["service_period"] = hourly_df["hour_of_day"].apply(classify_period)
    origin_departures["service_period"] = origin_departures["dep_hour"].apply(classify_period)
    
    # Peak vs Non-Peak identification
    # Peak is Morning Peak (7-10) and Evening Peak (16-19) -> 8 total peak hours
    hourly_df["is_peak_hour"] = hourly_df["hour_of_day"].isin([7, 8, 9, 10, 16, 17, 18, 19])
    
    # Period summary metrics
    period_summary = hourly_df.groupby("service_period")["trip_count"].agg(
        total_trips="sum",
        avg_trips_per_hour="mean",
        hour_count="count"
    ).reset_index()
    period_summary["pct_of_total"] = (period_summary["total_trips"] / len(origin_departures) * 100).round(2)
    
    peak_trips = int(hourly_df[hourly_df["is_peak_hour"]]["trip_count"].sum())
    non_peak_trips = int(hourly_df[~hourly_df["is_peak_hour"]]["trip_count"].sum())
    
    summary = {
        "busiest_hour": int(hourly_df.loc[hourly_df["trip_count"].idxmax(), "hour_of_day"]),
        "busiest_hour_trips": int(hourly_df["trip_count"].max()),
        "quietest_operating_hour": int(hourly_df.loc[hourly_df[hourly_df["hour_of_day"] >= 4]["trip_count"].idxmin(), "hour_of_day"]),
        "quietest_hour_trips": int(hourly_df[hourly_df["hour_of_day"] >= 4]["trip_count"].min()),
        "peak_hours_total_trips": peak_trips,
        "peak_hours_pct": round(peak_trips / len(origin_departures) * 100, 2),
        "non_peak_hours_total_trips": non_peak_trips,
        "non_peak_hours_pct": round(non_peak_trips / len(origin_departures) * 100, 2),
        "avg_hourly_peak_trips": round(peak_trips / 8, 1),
        "avg_hourly_nonpeak_trips": round(non_peak_trips / 16, 1),
        "period_breakdown": period_summary.to_dict(orient="records")
    }
    
    return hourly_df, summary, origin_departures


def plot_hourly_trip_distribution(hourly_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate professional bar chart of hourly trip distribution with service period coloring."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    period_palette = {
        "Early Morning": "#60a5fa",
        "Morning Peak": "#ef4444",
        "Midday / Afternoon": "#f59e0b",
        "Evening Peak": "#dc2626",
        "Night / Low Activity": "#64748b"
    }
    
    colors = [period_palette.get(p, "#3b82f6") for p in hourly_df["service_period"]]
    bars = ax.bar(hourly_df["hour_of_day"], hourly_df["trip_count"], color=colors, edgecolor="#1e293b", width=0.75)
    
    # Annotate values on top of bars
    for bar in bars:
        h = bar.get_height()
        if h > 100:
            ax.text(bar.get_x() + bar.get_width() / 2, h + 45, f"{int(h):,}",
                    ha="center", va="bottom", fontsize=8.5, fontweight="bold", rotation=0)
            
    # Draw horizontal average line
    mean_trips = hourly_df["trip_count"].mean()
    ax.axhline(mean_trips, color="#1e3a8a", linestyle="--", linewidth=1.5,
               label=f"24-Hour Mean Service ({mean_trips:.0f} trips/hr)")
    
    # Custom legend for periods
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=color, edgecolor="#1e293b", label=period)
        for period, color in period_palette.items()
    ]
    legend_elements.append(plt.Line2D([0], [0], color="#1e3a8a", linestyle="--", linewidth=1.5,
                                      label=f"24-Hour Mean: {mean_trips:.0f} trips/hr"))
    
    ax.legend(handles=legend_elements, loc="upper left", frameon=True, fontsize=10)
    
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(24)], rotation=45, ha="right")
    ax.set_xlabel("Scheduled Departure Hour (Diurnal 24-Hour Format)", fontweight="bold")
    ax.set_ylabel("Scheduled Trips Departing", fontweight="bold")
    ax.set_title("RouteRanker: Hourly Public Transit Scheduled Service Distribution (TGSRTC)", fontweight="bold", pad=15)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "01_hourly_trip_distribution.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_hourly_service_activity_line(hourly_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate high-service activity line chart with shaded peak windows."""
    fig, ax = plt.subplots(figsize=(12, 6))
    
    x = hourly_df["hour_of_day"]
    y = hourly_df["trip_count"]
    
    ax.plot(x, y, color="#2563eb", marker="o", markersize=6, linewidth=2.5, label="Scheduled Hourly Service")
    ax.fill_between(x, y, color="#93c5fd", alpha=0.35)
    
    # Shade Morning Peak (07:00 - 10:59) and Evening Peak (16:00 - 19:59)
    ax.axvspan(7, 10, color="#fca5a5", alpha=0.3, label="Morning Peak Window (07:00–11:00)")
    ax.axvspan(16, 19, color="#f87171", alpha=0.3, label="Evening Peak Window (16:00–20:00)")
    
    # Annotate peaks
    max_idx = hourly_df["trip_count"].idxmax()
    max_hour = hourly_df.loc[max_idx, "hour_of_day"]
    max_val = hourly_df.loc[max_idx, "trip_count"]
    ax.annotate(f"Peak Service Hub\n({max_hour:02d}:00 - {max_val:,} trips)",
                xy=(max_hour, max_val), xytext=(max_hour - 3.5, max_val - 250),
                arrowprops=dict(facecolor="#991b1b", shrink=0.08, width=1.5, headwidth=6),
                fontsize=9.5, fontweight="bold", color="#991b1b")
                
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(24)], rotation=45, ha="right")
    ax.set_xlabel("Hour of Day", fontweight="bold")
    ax.set_ylabel("Total Scheduled Trips", fontweight="bold")
    ax.set_title("RouteRanker: Diurnal Transit Service Activity Curve with Peak Windows", fontweight="bold", pad=15)
    ax.legend(loc="upper left", frameon=True)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "02_hourly_service_activity.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_peak_vs_nonpeak_comparison(hourly_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate comparative visual showing total and hourly service density between peak and non-peak periods."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    
    peak_df = hourly_df[hourly_df["is_peak_hour"]]
    non_peak_df = hourly_df[~hourly_df["is_peak_hour"]]
    
    # 1. Total Volume Comparison
    totals = [peak_df["trip_count"].sum(), non_peak_df["trip_count"].sum()]
    labels = ["Peak Hours\n(8 hrs: 07-11h, 16-20h)", "Non-Peak Hours\n(16 hrs)"]
    colors = ["#ef4444", "#3b82f6"]
    
    bars1 = ax1.bar(labels, totals, color=colors, edgecolor="#1e293b", width=0.55)
    ax1.set_ylabel("Total Scheduled Trips", fontweight="bold")
    ax1.set_title("Total Scheduled Trip Volume", fontweight="bold", pad=12)
    
    total_all = sum(totals)
    for bar in bars1:
        h = bar.get_height()
        pct = (h / total_all) * 100
        ax1.text(bar.get_x() + bar.get_width() / 2, h / 2, f"{int(h):,}\n({pct:.1f}%)",
                 ha="center", va="center", color="white", fontweight="bold", fontsize=11)
        
    # 2. Hourly Service Intensity (Trips per Hour)
    rates = [peak_df["trip_count"].mean(), non_peak_df["trip_count"].mean()]
    bars2 = ax2.bar(labels, rates, color=colors, edgecolor="#1e293b", width=0.55)
    ax2.set_ylabel("Average Trips Per Hour", fontweight="bold")
    ax2.set_title("Service Intensity (Trips / Hour)", fontweight="bold", pad=12)
    
    for bar in bars2:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 30, f"{h:.1f} trips/hr",
                 ha="center", va="bottom", color="#1e293b", fontweight="bold", fontsize=10.5)
        
    ax2.set_ylim(0, max(rates) * 1.2)
    fig.suptitle("RouteRanker: Peak vs. Non-Peak Scheduled Service Intensity Comparison", fontsize=14, fontweight="bold")
    
    plt.tight_layout()
    out_path = Path(output_dir) / "03_peak_vs_nonpeak_comparison.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_geographic_stop_density(stops_df: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate 2D spatial stop density heatmap across the Greater Hyderabad transit catchment area."""
    fig, ax = plt.subplots(figsize=(11, 8))
    
    # Filter valid coordinates in Telangana bounding box
    valid = stops_df[
        (stops_df["stop_lat"] >= 16.0) & (stops_df["stop_lat"] <= 19.0) &
        (stops_df["stop_lon"] >= 77.0) & (stops_df["stop_lon"] <= 80.5)
    ]
    
    # Hexbin density plot
    hb = ax.hexbin(
        valid["stop_lon"], valid["stop_lat"],
        gridsize=55, cmap="YlOrRd", mincnt=1, edgecolors="none", alpha=0.85
    )
    cb = fig.colorbar(hb, ax=ax, shrink=0.8, pad=0.02)
    cb.set_label("Stop Density (Stops per Spatial Hexagon)", fontweight="bold")
    
    # Overlay individual stop markers lightly
    ax.scatter(valid["stop_lon"], valid["stop_lat"], c="#1e293b", s=1.5, alpha=0.25, label=f"Bus Stops (N={len(valid):,})")
    
    # Annotate prominent transit hubs in Hyderabad
    hubs = [
        ("Secunderabad Station", 17.4338, 78.5045),
        ("Koti / CBS Hub", 17.3822, 78.4831),
        ("Mehdipatnam Hub", 17.3916, 78.4385),
        ("Lingampally Hub", 17.4938, 78.3204),
        ("Afzalgunj Hub", 17.3756, 78.4772)
    ]
    
    for name, lat, lon in hubs:
        ax.plot(lon, lat, marker="*", color="#0284c7", markersize=12)
        ax.annotate(name, xy=(lon, lat), xytext=(lon + 0.03, lat + 0.02),
                    fontsize=8.5, fontweight="bold", color="#0f172a",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="#ffffff", alpha=0.8, edgecolor="#94a3b8"))
        
    ax.set_xlabel("Longitude (°E)", fontweight="bold")
    ax.set_ylabel("Latitude (°N)", fontweight="bold")
    ax.set_title("RouteRanker: Greater Hyderabad Transit Stop Density Heatmap", fontweight="bold", pad=15)
    ax.legend(loc="upper right", frameon=True)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "06_geographic_stop_density_heatmap.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)


def plot_hourly_service_activity_heatmap(origin_departures: pd.DataFrame, output_dir: str = "outputs/eda/visualizations") -> str:
    """Generate heatmap matrix showing hourly service activity across service periods or diurnal hours."""
    fig, ax = plt.subplots(figsize=(12, 5))
    
    # Group by service period and hour
    hourly_period = origin_departures.groupby(["service_period", "dep_hour"]).size().unstack(fill_value=0)
    
    # Desired period order
    period_order = ["Early Morning", "Morning Peak", "Midday / Afternoon", "Evening Peak", "Night / Low Activity"]
    hourly_period = hourly_period.reindex(index=period_order, fill_value=0)
    
    sns.heatmap(hourly_period, cmap="Blues", annot=True, fmt=",d", cbar_kws={'label': 'Scheduled Trips'},
                linewidths=0.5, linecolor="#cbd5e1", ax=ax)
                
    ax.set_xlabel("Hour of Day (00:00 to 23:00)", fontweight="bold")
    ax.set_ylabel("Service Period", fontweight="bold")
    ax.set_title("RouteRanker: Hourly Service Activity Density Matrix by Transit Period", fontweight="bold", pad=15)
    
    plt.tight_layout()
    out_path = Path(output_dir) / "08_hourly_service_activity_heatmap.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    return str(out_path)
