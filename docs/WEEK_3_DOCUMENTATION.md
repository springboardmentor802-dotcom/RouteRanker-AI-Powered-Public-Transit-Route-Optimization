# RouteRanker — Week 3 Documentation
## Exploratory Data Analysis and Route Analysis

### 1. Overview
Week 3 focused on Exploratory Data Analysis (EDA) of public transit GTFS datasets for RouteRanker, an AI-powered public transit route optimization project.

The objective was to understand transit service patterns, analyze scheduled departures, visualize stop locations, and identify routes that may need further investigation.

### 2. Objectives
- Analyze the available GTFS datasets.
- Study scheduled trip and departure patterns.
- Identify peak scheduled departure hours.
- Generate stop-density heatmaps.
- Identify candidate low-service routes.
- Detect potentially overlapping routes and matching stop sequences.
- Prepare outputs for subsequent travel-time validation and route optimization.

### 3. Datasets
EDA was performed across 10 dataset folders:

1. Ahmedabad
2. Bangalore MTC
3. Bus dataset
4. Chennai
5. Delhi DTC
6. Kochi Transport
7. Mumbai
8. Pune
9. Rajkot
10. Telangana TGSRTC

The datasets were analyzed using available GTFS files, including `stops.txt`, `routes.txt`, `trips.txt`, and `stop_times.txt`, depending on availability.

### 4. Methodology
The EDA workflow included:

- Loading and inspecting GTFS data.
- Extracting scheduled departure times.
- Grouping departures by hour to identify peak scheduled service periods.
- Plotting stop locations to understand their spatial distribution.
- Generating route-review and low-service candidate reports.
- Comparing ordered route stop sequences to identify potential matches.
- Exporting charts and CSV reports for further analysis.

### 5. Key Findings

#### 5.1 Peak Scheduled Departure Hours

| Dataset | Peak departure hour | Departures in peak hour |
|---|---:|---:|
| Ahmedabad | 07:00 | 1,072 |
| Bangalore MTC | 08:00 | 4,504 |
| Bus dataset | 15:00 | 5,982 |
| Chennai | 14:00 | 3,071 |
| Delhi DTC | 15:00 | 608 |
| Kochi Transport | 06:00 | 933 |
| Mumbai | 08:00 | 6,485 |
| Pune | 08:00 | 1,186 |
| Rajkot | 16:00 | 234 |
| Telangana TGSRTC | 07:00 | 3,183 |

These values represent scheduled trip departures, not actual passenger demand. The results indicate that peak scheduled service times vary across datasets.

#### 5.2 Stop-Density Analysis
Stop-density heatmaps were generated for all 10 datasets. These visualizations help examine the spatial distribution of transit stops and identify areas with relatively high or low stop concentrations.

#### 5.3 Route Overlap and Sequence Analysis
The analysis generated candidate reports for potentially overlapping routes and matching ordered stop sequences. These matches can help identify routes for further investigation.

A matching stop sequence does not automatically mean that two routes are duplicates. Direction, service patterns, timing, and route geometry must also be considered.

#### 5.4 Low-Service Route Candidates
A CSV report was generated to identify routes that may warrant further review based on the implemented service-frequency criteria. These are candidates for investigation, not confirmed routes that should be removed.

### 6. Generated Deliverables

The main outputs are stored under `processed_data/eda_charts/`.

- `hourly_scheduled_departures.png`
- `hourly_departure_profile_by_dataset.png`
- `distance_distribution.png`
- `trips_vs_distance.png`
- `routes_to_review.csv`
- `low_service_route_candidates.csv`
- `route_overlap_candidates.csv`
- `ordered_route_sequence_matches.csv`
- `stop_density/` — stop-density heatmaps for the 10 datasets

The main analysis script is `eda_features.py`. Related scripts include `check_trip_durations.py` and `route_search.py`.

### 7. Limitations
- GTFS scheduled times do not necessarily represent actual travel times.
- Scheduled departure frequency does not directly measure passenger demand.
- Low-service and route-overlap reports identify candidates that require validation.
- Dataset coverage, time ranges, and service definitions may differ.
- Further validation is required before using these results for operational route recommendations.

### 8. Next Steps
1. Validate travel-time calculations and scheduled stop-time data.
2. Investigate route-overlap and low-service candidates.
3. Evaluate clustering results for route patterns.
4. Integrate validated features into the RouteRanker optimization workflow.
5. Document model evaluation and final results.

### 9. Conclusion
Week 3 established the EDA outputs and initial route-analysis reports for 10 transit datasets. The generated visualizations and CSV reports provide a foundation for further travel-time validation, route-pattern evaluation, and optimization in RouteRanker.
