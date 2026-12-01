# Week 2 Documentation – RouteRanker

## Delhi Data Preparation, Validation, EDA and Feature Engineering

### 1. Objective

The objective of this milestone was to prepare the Delhi GTFS feed for route-level analysis, validate schedule data, engineer route features and produce exploratory data analysis outputs. The current RouteRanker project scope is Delhi only.

### 2. Data Preparation

The active GTFS source is the combined DTC/DIMTS feed in `dataset/bus`.

The preparation process uses the principal GTFS tables:

- `routes.txt`
- `trips.txt`
- `stops.txt`
- `stop_times.txt`
- `calendar.txt`

The feed contains 2,403 routes, 89,393 trips, 10,559 stops and 3,724,320 stop-time records. The prepared route-level dataset contains 2,403 rows and 71 columns:

`processed_data/bus_route_features_with_observed_passengers.csv`

### 3. Data Quality and Schedule Validation

The Delhi feed was checked for duplicate identifiers, broken references and schedule-time consistency.

The identifier and reference checks found no duplicate route, trip or stop IDs and no broken references between the checked GTFS tables.

The schedule-time validation summary for the Delhi bus feed reported:

- 89,393 trips examined.
- Zero invalid stop sequences.
- Zero invalid arrival/departure values.
- Zero time-order violations.
- Zero missing or negative trip durations.
- Five trips longer than 12 hours.
- 1,342 trips with stop-time gaps longer than 60 minutes.

The long-duration and long-gap records were retained as review findings rather than automatically treated as errors. GTFS times can extend beyond 24:00 to represent service after midnight.

### 4. Route-Level Feature Engineering

The prepared route-level feature dataset contains 2,403 unique route IDs and 71 columns.

The observed-ticketing availability summary is:

| Ticketing availability | Routes |
|---|---:|
| Observed ticketing data available | 969 |
| No observed ticketing data available | 1,434 |
| Total | 2,403 |

The prepared dataset contains 1,044,671 uniquely mapped ticket records and 1,123,642 recorded passengers.

These counts represent mapped ticketing observations. Routes without mapped ticketing observations must not be assumed to have zero passenger demand.

### 5. Missing-Value Review

The route-level EDA missing-value summary identified two missing feature values:

- `mean_trip_duration_minutes`: one route.
- `median_trip_duration_minutes`: one route.

Both missing values belong to route 5329. Its five trips were excluded from the duration average. The missing values are documented rather than silently replaced with zero.

### 6. Exploratory Data Analysis

Delhi route-level EDA outputs are stored under:

`processed_data/eda/bus/`

The inspected outputs include:

- Route service summaries.
- Scheduled departures by hour.
- Route and stop density visualizations.
- Trip duration and distance distributions.
- Low scheduled-service route candidates.
- Routes requiring schedule review.
- Shared-stop overlap candidates.
- Ordered route-sequence comparisons.

The route service summary contains 2,403 route records. Its route IDs match the prepared route-level feature dataset exactly: no route IDs were present in only one of the two files.

The low-service candidate and route-overlap outputs are screening evidence. They do not, by themselves, establish operational inefficiency or justify merging or removing routes.

### 7. Schedule-Time Interpretation

GTFS arrival and departure times represent scheduled service. Derived trip durations, departure profiles and stop-time gaps are schedule-based measures, not observed vehicle travel times.

Repeated stops, long gaps and unusual durations require contextual review. A flagged record is not automatically a data error or evidence of an actual service disruption.

### 8. Week 2 Deliverables

The principal outputs for this milestone include:

1. `processed_data/bus_route_features_with_observed_passengers.csv`
2. `processed_data/eda/bus/route_service_summary.csv`
3. `processed_data/eda/bus/missing_values.csv`
4. `processed_data/eda/bus/numerical_summary.csv`
5. Delhi schedule-time validation outputs under `processed_data/validation/`
6. Delhi route-level EDA tables and visualizations under `processed_data/eda/bus/`

### 9. Limitations

GTFS data describes planned service and does not prove that scheduled trips operated. Ticketing data covers only uniquely mapped records and is not necessarily a complete count of all passenger boardings.

Route-level features and EDA screening results should therefore be interpreted within their data-coverage limitations. Schedule-based frequency or duration measures must not be presented as observed passenger demand or measured vehicle performance.

### 10. Outcome and Next Steps

The Delhi route-level feature dataset and EDA outputs were checked for route coverage and key data-quality issues. The route summary and prepared feature dataset contain the same 2,403 route IDs.

The next stages use these prepared outputs for passenger-demand modelling, scheduled-service intensity classification and evidence-based route review. Model evaluation and optimization scenarios must retain their separate limitations and must not be presented as implemented operational changes.
