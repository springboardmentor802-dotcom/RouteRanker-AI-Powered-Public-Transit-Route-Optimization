# RouteRanker – Week 3 Documentation

## Delhi Exploratory Data Analysis and Route Analysis

### 1. Overview

Week 3 focused on exploratory data analysis (EDA) of the combined Delhi DTC/DIMTS bus GTFS feed. The objective was to understand scheduled service patterns, examine route and stop distributions, identify low-service candidates and investigate potential route overlaps.

The current project scope is Delhi only.

### 2. Objectives

- Analyze Delhi route and trip characteristics.
- Examine scheduled departures by hour.
- Study route and stop distributions.
- Identify low scheduled-service candidates for review.
- Examine shared-stop overlap and ordered stop-sequence matches.
- Identify schedule records that warrant further investigation.

### 3. Dataset

The EDA uses the combined Delhi bus feed under `dataset/bus`.

The route service summary contains 2,403 Delhi routes. The EDA route IDs were independently compared with the prepared route-level feature dataset. Both contain 2,403 route IDs, with no IDs missing from either dataset.

### 4. Methodology

The EDA workflow included:

- Summarizing scheduled trips and distinct stops served by route.
- Grouping scheduled departures by hour.
- Examining route-level duration and distance distributions.
- Visualizing route and stop density.
- Identifying low scheduled-service candidates.
- Reviewing routes with unusual schedule characteristics.
- Comparing shared stops and ordered stop sequences.

All frequency and time-based findings are derived from GTFS schedule information unless explicitly identified as observed ticketing data.

### 5. Key Findings

#### 5.1 Route Service Summary

The Delhi route service summary contains 2,403 route records. It includes scheduled trip counts and distinct stops served by route.

The prepared route-level feature dataset and EDA route summary have matching route-ID coverage.

#### 5.2 Scheduled Departures

The hourly scheduled departure profile is available in:

`processed_data/eda/bus/hourly_scheduled_departures.csv`

The corresponding visualization is:

`processed_data/eda/bus/hourly_scheduled_departures.png`

These outputs describe scheduled departures, not actual operated trips or passenger demand.

#### 5.3 Low-Service Route Candidates

The low-service candidate report contains 643 routes:

`processed_data/eda/bus/low_service_route_candidates.csv`

The report identifies routes for further schedule review based on the implemented service criteria. A low scheduled trip count alone does not establish that a route is inefficient or should be removed.

#### 5.4 Routes Requiring Review

The route review report contains 12 entries:

`processed_data/eda/bus/routes_to_review.csv`

These entries identify unusual schedule characteristics, including long trip durations or large gaps between scheduled stop times. They are review flags, not confirmed GTFS errors or evidence of actual service disruption.

#### 5.5 Shared-Stop Overlap

The shared-stop overlap candidate report contains 5,948 route pairs:

`processed_data/eda/bus/shared_stop_overlap_candidates.csv`

These pairs are candidates for further structural comparison. Shared stops do not prove that two routes are duplicates or suitable for merging.

#### 5.6 Ordered Stop-Sequence Matches

The ordered route-sequence comparison contains 68 exact ordered sequence matches:

`processed_data/eda/bus/ordered_route_sequence_matches.csv`

An exact sequence match is evidence of structural similarity in the compared data. It does not independently establish that the routes have identical service, direction, timing, operational ownership or passenger usage.

### 6. Generated Deliverables

The Delhi EDA outputs are stored under:

`processed_data/eda/bus/`

The available outputs include:

- `route_service_summary.csv`
- `hourly_scheduled_departures.csv`
- `hourly_scheduled_departures.png`
- `low_service_route_candidates.csv`
- `routes_to_review.csv`
- `shared_stop_overlap_candidates.csv`
- `ordered_route_sequence_matches.csv`
- `missing_values.csv`
- `numerical_summary.csv`
- `top_routes.csv`
- `bottom_routes.csv`
- `top_15_routes.png`
- `distance_distribution.png`
- `duration_distribution.png`
- `trips_vs_distance.png`
- `trip_distribution.png`
- `route_density_heatmap.png`
- `stop_density_heatmap.png`

### 7. Limitations

- GTFS scheduled departures do not prove that trips operated.
- Scheduled frequency is not a direct measure of passenger demand.
- Long schedule gaps and unusual durations require contextual review.
- Shared-stop overlap and matching sequences do not establish duplicate routes.
- Candidate lists are intended for investigation, not automatic operational decisions.
- Stop-density visualizations describe the available stop coordinates and do not measure passenger activity.

### 8. Next Steps

The next stages use the validated Delhi features and EDA outputs for passenger-demand modelling, scheduled-service intensity classification and evidence-based route review. Model evaluation and proposed optimization scenarios must be assessed separately from operational implementation.

### 9. Conclusion

The Delhi EDA stage produced route service summaries, scheduled departure profiles, route and stop visualizations, low-service candidates and route-overlap investigation outputs. These artifacts provide an evidence base for subsequent modelling and route review while retaining the distinction between scheduled service and observed operations.
