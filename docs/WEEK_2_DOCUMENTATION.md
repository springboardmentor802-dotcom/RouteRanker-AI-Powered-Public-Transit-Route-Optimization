# Week 2 Documentation – RouteRanker
## Data Preparation, Cleaning and Feature Engineering

### 1. Objective
The objective of Week 2 was to prepare the collected GTFS datasets for analysis by checking data consistency, processing transit information and generating route-level features for the RouteRanker project.

### 2. Data Preparation
The GTFS datasets collected during Week 1 were used as the input for data preparation.

The main files considered during processing included:

- `stops.txt` – stop names and geographic coordinates.
- `routes.txt` – route identifiers and route information.
- `trips.txt` – trips associated with routes and service IDs.
- `stop_times.txt` – scheduled arrival and departure times at stops.
- `calendar.txt` – service operating days and date ranges, when available.

The data was organized to support route analysis across the available transit datasets.

### 3. Data Cleaning and Quality Handling
The project included dataset validation and consistency checks to identify issues that could affect downstream processing.

The checks covered duplicate identifiers, invalid references between GTFS tables, missing stop coordinates and trips without stop-time records.

These checks helped assess the structural quality of the input data. Any additional cleaning or correction should be documented according to the operations actually performed by the processing scripts.

### 4. Feature Engineering
Route-level feature processing was performed to convert raw GTFS information into structured data suitable for further analysis.

The generated output files include:

- `Ahmedabad_gtfs_compat_route_features.csv`
- `bangalore_mtc_route_features.csv`
- `bus_route_features.csv`
- `chennai-unified-gtfs_route_features.csv`
- `delhi-dtc-20feb19_route_features.csv`
- `KochiTransport_route_features.csv`
- `mumbai_gtfs_compat_route_features.csv`
- `pune_mdb-3137-202610080025_route_features.csv`
- `Rajkot_gtfs_compat_route_features.csv`
- `telangana_opendata_gtfs_tgsrtc_08_february_2026_route_features.csv`

These files are stored in the `processed_data` directory.

An additional file, `telangana_route_features.csv`, was also present as an earlier Telangana processing output.

### 5. Time-Based Features
GTFS stop-time records contain scheduled arrival and departure times. These timestamps can be used to derive time-based features, such as:

- Scheduled departure hour.
- Time differences between consecutive stops.
- Scheduled trip duration, where the required timestamps are available.
- Day-of-week or weekday/weekend indicators, when service-calendar information is available and correctly applied.

These features can support the analysis of transit schedules and travel-time patterns. Their actual availability in each generated CSV should be confirmed by inspecting the output columns.

### 6. Route-Level Analysis
Route-level features provide a structured representation of transit services and can support comparisons between routes and datasets.

Potential analysis areas include:

- Number of trips associated with a route.
- Scheduled service frequency.
- Number and sequence of stops.
- Scheduled travel time between stops.
- Differences in service patterns across datasets.

The exact features available depend on the implementation of the processing script and the source GTFS data.

### 7. Week 2 Deliverables
The principal deliverables identified for this stage are:

1. Route-feature CSV outputs for 10 transit datasets.
2. An earlier Telangana route-feature CSV.
3. Data preparation and feature-processing scripts.
4. Processed data organized for subsequent exploratory data analysis and route analysis.

### 8. Outcome
Week 2 established the processed route-feature datasets needed for the next stages of RouteRanker. These outputs provide a basis for exploring scheduled transit patterns, comparing route characteristics and preparing data for further analysis.

### 9. Limitations
GTFS schedule data describes planned transit operations. It does not, by itself, provide actual passenger counts or observed passenger demand. Similarly, scheduled travel times should not be presented as real-world measured travel times unless they have been validated against actual observations.

### 10. Next Steps
The next stage focuses on exploratory data analysis (EDA), including examining stop distributions, scheduled departures by hour, route patterns and possible service gaps. Further work includes validating travel-time calculations and evaluating clustering results.

**Note:** This document describes the generated artifacts and intended processing workflow. The exact feature columns and completed cleaning operations should be verified against the project's scripts and CSV outputs before making more specific claims.