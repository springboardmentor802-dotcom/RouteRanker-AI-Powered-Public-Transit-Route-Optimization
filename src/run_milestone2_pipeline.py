"""
run_milestone2_pipeline.py
End-to-End Orchestration Script for RouteRanker Milestone 2:
Exploratory Data Analysis (Week 3) and Data Preprocessing & Preparation (Week 4).
"""

from pathlib import Path
import json
import time
import pandas as pd
import numpy as np

from src.data_loader import load_gtfs_dataset
from src.eda import (
    analyze_dataset_overview,
    analyze_hourly_service_windows,
    plot_hourly_trip_distribution,
    plot_hourly_service_activity_line,
    plot_peak_vs_nonpeak_comparison,
    plot_geographic_stop_density,
    plot_hourly_service_activity_heatmap
)
from src.route_analysis import (
    compute_route_frequency_metrics,
    identify_underutilized_route_candidates,
    plot_top_bottom_route_frequency,
    plot_route_stop_coverage_comparison,
    plot_route_stop_distribution_heatmap,
    plot_route_hourly_service_heatmap,
    plot_underutilized_routes_profile
)
from src.route_overlap import (
    compute_pairwise_route_overlap,
    plot_route_overlap_heatmap,
    plot_route_overlap_distribution
)
from src.data_preprocessing import clean_gtfs_dataset
from src.feature_engineering import engineer_route_features
from src.dataset_preparation import (
    prepare_clustering_dataset,
    prepare_classification_dataset,
    split_and_scale_datasets
)


def run_milestone2_pipeline():
    start_time = time.time()
    print("=" * 80)
    print(" ROUTERANKER: MILESTONE 2 - EDA & DATA PROCESSING PIPELINE")
    print("=" * 80)
    
    # Setup directories
    eda_out = Path("outputs/eda")
    viz_out = Path("outputs/eda/visualizations")
    proc_out = Path("data/processed")
    
    eda_out.mkdir(parents=True, exist_ok=True)
    viz_out.mkdir(parents=True, exist_ok=True)
    proc_out.mkdir(parents=True, exist_ok=True)
    
    # -------------------------------------------------------------
    # Step 1: Ingest GTFS Dataset
    # -------------------------------------------------------------
    print("\n[STEP 1/7] Ingesting authentic Hyderabad TGSRTC GTFS dataset...")
    dataset = load_gtfs_dataset("data/raw")
    
    # -------------------------------------------------------------
    # Step 2: Week 3 Task 1 & 2 - Overview & Peak Hour Analysis
    # -------------------------------------------------------------
    print("\n[STEP 2/7] Executing Week 3 Tasks 1 & 2: Dataset Profiling & Diurnal Windows...")
    overview_stats = analyze_dataset_overview(dataset)
    hourly_df, peak_summary, origin_departures = analyze_hourly_service_windows(dataset)
    
    # Save peak hour analysis CSV
    hourly_csv_path = eda_out / "peak_hour_analysis.csv"
    hourly_df.to_csv(hourly_csv_path, index=False)
    print(f" -> Saved: {hourly_csv_path}")
    
    # Generate Visualizations 1, 2, 3, 6, 8
    print(" -> Generating time-window and spatial visualizations...")
    v1 = plot_hourly_trip_distribution(hourly_df, str(viz_out))
    v2 = plot_hourly_service_activity_line(hourly_df, str(viz_out))
    v3 = plot_peak_vs_nonpeak_comparison(hourly_df, str(viz_out))
    v6 = plot_geographic_stop_density(dataset["stops"], str(viz_out))
    v8 = plot_hourly_service_activity_heatmap(origin_departures, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 3: Week 3 Task 3, 4, 6 - Route Frequency & Underutilization
    # -------------------------------------------------------------
    print("\n[STEP 3/7] Executing Week 3 Tasks 3, 4, 6: Route Frequencies & Underutilization...")
    route_metrics = compute_route_frequency_metrics(dataset)
    underutilized_df = identify_underutilized_route_candidates(route_metrics)
    
    # Save CSVs
    freq_csv_path = eda_out / "route_frequency_analysis.csv"
    underutilized_csv_path = eda_out / "underutilized_route_candidates.csv"
    route_metrics.to_csv(freq_csv_path, index=False)
    underutilized_df.to_csv(underutilized_csv_path, index=False)
    print(f" -> Saved: {freq_csv_path}")
    print(f" -> Saved: {underutilized_csv_path}")
    
    # Generate Visualizations 4, 5, 7, 9, 12
    print(" -> Generating route-level distribution heatmaps and profiles...")
    v4 = plot_top_bottom_route_frequency(route_metrics, str(viz_out))
    v5 = plot_route_stop_coverage_comparison(route_metrics, str(viz_out))
    v7 = plot_route_stop_distribution_heatmap(route_metrics, str(viz_out))
    v9 = plot_route_hourly_service_heatmap(dataset, route_metrics, str(viz_out), top_n=25)
    v12 = plot_underutilized_routes_profile(underutilized_df, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 4: Week 3 Task 5 - Route Overlap Detection
    # -------------------------------------------------------------
    print("\n[STEP 4/7] Executing Week 3 Task 5: Route Overlap & Jaccard Similarity Detection...")
    overlap_df, overlap_matrix_df, high_overlap_df = compute_pairwise_route_overlap(dataset, min_trips_threshold=5, top_n_matrix=25)
    
    # Save route overlap CSV
    overlap_csv_path = eda_out / "route_overlap_analysis.csv"
    overlap_df.to_csv(overlap_csv_path, index=False)
    print(f" -> Saved: {overlap_csv_path}")
    
    # Generate Visualizations 10, 11
    print(" -> Generating route overlap heatmap and similarity distributions...")
    v10 = plot_route_overlap_heatmap(overlap_matrix_df, str(viz_out))
    v11 = plot_route_overlap_distribution(overlap_df, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 5: Generate outputs/eda/eda_summary.txt
    # -------------------------------------------------------------
    print("\n[STEP 5/7] Compiling Week 3 EDA executive summary text...")
    eda_summary_text = f"""================================================================================
ROUTERANKER: WEEK 3 EXPLORATORY DATA ANALYSIS (EDA) EXECUTIVE SUMMARY
Project: RouteRanker – AI-Powered Public Transit Route Optimization
Dataset: Hyderabad TGSRTC GTFS Dataset (Open Data Telangana)
================================================================================

1. DATASET SCALE AND INVENTORY
--------------------------------------------------------------------------------
- Total Cataloged Routes:      {overview_stats['num_routes']:,}
- Total Scheduled Trips:       {overview_stats['num_trips']:,}
- Total Physical Bus Stops:    {overview_stats['num_stops']:,}
- Total Scheduled Stop Events: {overview_stats['num_stop_times']:,}
- Calendar Active Days:        {overview_stats['calendar_patterns']['days_active']}
- Trips Per Route:             Mean = {overview_stats['trips_per_route']['mean']} | Median = {overview_stats['trips_per_route']['median']} | Max = {overview_stats['trips_per_route']['max']}
- Stops Per Trip:              Mean = {overview_stats['stops_per_trip']['mean']} | Median = {overview_stats['stops_per_trip']['median']} | Max = {overview_stats['stops_per_trip']['max']}
- Stops Per Route:             Mean = {overview_stats['stops_per_route']['mean']} | Median = {overview_stats['stops_per_route']['median']} | Max = {overview_stats['stops_per_route']['max']}

2. HIGH-SERVICE-ACTIVITY TIME WINDOWS (HOURLY DEPARTURES)
--------------------------------------------------------------------------------
- Busiest Operating Hour:      {peak_summary['busiest_hour']:02d}:00 with {peak_summary['busiest_hour_trips']:,} scheduled departures
- Morning Peak Period:         07:00–10:59 (Total Scheduled Trips: {hourly_df[hourly_df['hour_of_day'].isin([7,8,9,10])]['trip_count'].sum():,})
- Evening Peak Period:         16:00–19:59 (Total Scheduled Trips: {hourly_df[hourly_df['hour_of_day'].isin([16,17,18,19])]['trip_count'].sum():,})
- Combined Peak Volume:        {peak_summary['peak_hours_total_trips']:,} trips ({peak_summary['peak_hours_pct']}%) across 8 peak hours
- Non-Peak Volume:             {peak_summary['non_peak_hours_total_trips']:,} trips ({peak_summary['non_peak_hours_pct']}%) across 16 off-peak hours
- Peak Service Intensity:      {peak_summary['avg_hourly_peak_trips']} trips/hour
- Non-Peak Intensity:          {peak_summary['avg_hourly_nonpeak_trips']} trips/hour
- Service Intensity Ratio:     {peak_summary['avg_hourly_peak_trips'] / max(1.0, peak_summary['avg_hourly_nonpeak_trips']):.2f}x higher during peak windows

3. ROUTE USAGE AND SERVICE PATTERNS
--------------------------------------------------------------------------------
- Top 5 Highest-Frequency Routes:
{route_metrics.head(5)[['route_id', 'route_long_name', 'total_trips', 'unique_stops']].to_string(index=False)}

- Bottom 5 Lowest-Frequency Routes:
{route_metrics.tail(5)[['route_id', 'route_long_name', 'total_trips', 'unique_stops']].to_string(index=False)}

- Service Tier Quartiles:
  * High Scheduled Service (>= {route_metrics['total_trips'].quantile(0.75):.0f} trips): {sum(route_metrics['service_tier'] == 'High Scheduled Service')} routes
  * Medium Scheduled Service ({route_metrics['total_trips'].quantile(0.25):.0f}–{route_metrics['total_trips'].quantile(0.75):.0f} trips): {sum(route_metrics['service_tier'] == 'Medium Scheduled Service')} routes
  * Low Scheduled Service (<= {route_metrics['total_trips'].quantile(0.25):.0f} trips): {sum(route_metrics['service_tier'] == 'Low Scheduled Service')} routes

4. ROUTE OVERLAP AND JACCARD SIMILARITY FINDINGS
--------------------------------------------------------------------------------
- Analyzed Overlapping Route Pairs: {len(overlap_df):,} pairs sharing >= 1 stop
- Highly Overlapping Pairs:         {len(high_overlap_df):,} pairs (Jaccard >= 0.40 or Shared Stops >= 15)
- Mean Jaccard Similarity:          {overlap_df['jaccard_similarity'].mean():.4f}
- Max Jaccard Similarity:           {overlap_df['jaccard_similarity'].max():.4f}
- Top 5 Overlapping Route Pairs:
{overlap_df.head(5)[['route_name_a', 'route_name_b', 'shared_stops_count', 'jaccard_similarity', 'max_containment_pct']].to_string(index=False)}

* CRITICAL INTERPRETATION NOTE:
Route overlap indicates common corridor utilization. High overlap does not imply
inefficiency; arterial corridors naturally host multiple branching or express lines.

5. POTENTIALLY UNDERUTILIZED ROUTE CANDIDATES
--------------------------------------------------------------------------------
- Identified Candidate Routes:     {len(underutilized_df):,} routes
- Selection Criteria:              Total Trips <= 2, Unique Stops <= 25, Directional Imbalance
- Top 5 Candidate Routes:
{underutilized_df.head(5)[['route_id', 'route_long_name', 'total_trips', 'unique_stops', 'underutilization_score']].to_string(index=False)}

* CRITICAL DATASET LIMITATION:
These rankings reflect low scheduled service provision in the GTFS timetable.
GTFS data contains no passenger ticket or real-time occupancy counts.
Low service frequency must NOT be conflated with low passenger demand.
================================================================================
"""
    summary_path = eda_out / "eda_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(eda_summary_text)
    print(f" -> Saved: {summary_path}")
    
    # -------------------------------------------------------------
    # Step 6: Week 4 Task 7 - Data Cleaning & Validation
    # -------------------------------------------------------------
    print("\n[STEP 6/7] Executing Week 4 Task 7: GTFS Data Cleaning & Referential Integrity...")
    cleaned_dataset, cleaning_log = clean_gtfs_dataset(dataset, str(proc_out))
    
    # -------------------------------------------------------------
    # Step 7: Week 4 Tasks 8–12 - Feature Engineering, Scaling & Splitting
    # -------------------------------------------------------------
    print("\n[STEP 7/7] Executing Week 4 Tasks 8–12: Feature Engineering & Dataset Preparation...")
    route_features = engineer_route_features(cleaned_dataset)
    
    # Prepare unscaled clustering & classification datasets
    clustering_df = prepare_clustering_dataset(route_features, str(proc_out))
    classification_df, tier_metadata = prepare_classification_dataset(route_features, str(proc_out))
    
    # Perform leak-free 80:20 split and scaling
    split_metadata = split_and_scale_datasets(
        clustering_df=clustering_df,
        classification_df=classification_df,
        output_dir=str(proc_out),
        random_state=42
    )
    
    elapsed = round(time.time() - start_time, 2)
    print("\n" + "=" * 80)
    print(f" MILESTONE 2 PIPELINE EXECUTED SUCCESSFULLY IN {elapsed}s")
    print("=" * 80)
    print("\n[VERIFICATION OF GENERATED ARTIFACTS]")
    artifacts = [
        # Week 3 Deliverables
        "outputs/eda/peak_hour_analysis.csv",
        "outputs/eda/route_frequency_analysis.csv",
        "outputs/eda/route_overlap_analysis.csv",
        "outputs/eda/underutilized_route_candidates.csv",
        "outputs/eda/eda_summary.txt",
        "outputs/eda/visualizations/01_hourly_trip_distribution.png",
        "outputs/eda/visualizations/02_hourly_service_activity.png",
        "outputs/eda/visualizations/03_peak_vs_nonpeak_comparison.png",
        "outputs/eda/visualizations/04_top_bottom_route_frequency.png",
        "outputs/eda/visualizations/05_route_stop_coverage_comparison.png",
        "outputs/eda/visualizations/06_geographic_stop_density_heatmap.png",
        "outputs/eda/visualizations/07_route_stop_distribution_heatmap.png",
        "outputs/eda/visualizations/08_hourly_service_activity_heatmap.png",
        "outputs/eda/visualizations/09_route_hourly_service_heatmap.png",
        "outputs/eda/visualizations/10_route_overlap_heatmap.png",
        "outputs/eda/visualizations/11_route_overlap_distribution.png",
        "outputs/eda/visualizations/12_underutilized_routes_profile.png",
        # Week 4 Deliverables
        "data/processed/cleaned_routes.csv",
        "data/processed/cleaned_stops.csv",
        "data/processed/cleaned_trips.csv",
        "data/processed/cleaned_stop_times.csv",
        "data/processed/clustering_dataset.csv",
        "data/processed/classification_dataset.csv",
        "data/processed/train_clustering.csv",
        "data/processed/validation_clustering.csv",
        "data/processed/train_clustering_scaled.csv",
        "data/processed/validation_clustering_scaled.csv",
        "data/processed/train_classification.csv",
        "data/processed/validation_classification.csv",
        "data/processed/train_classification_scaled.csv",
        "data/processed/validation_classification_scaled.csv",
        "data/processed/feature_metadata.json",
        "data/processed/scalers/standard_scaler.joblib",
        "data/processed/scalers/minmax_scaler.joblib"
    ]
    
    all_present = True
    for item in artifacts:
        p = Path(item)
        if p.exists():
            size_kb = p.stat().st_size / 1024
            print(f"  [OK] {item:60s} ({size_kb:8.1f} KB)")
        else:
            print(f"  [FAIL] {item:60s} (MISSING)")
            all_present = False
            
    print(f"\nPipeline Status: {'100% Complete & Verified' if all_present else 'Incomplete'}")
    return all_present


if __name__ == "__main__":
    run_milestone2_pipeline()

