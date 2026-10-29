
# Week 1 Documentation – RouteRanker
## Dataset Collection, Inventory and Data Quality Assessment

### 1. Objective
The objective of Week 1 was to collect and organize General Transit Feed Specification (GTFS) datasets and understand their structure before developing the RouteRanker public transit route optimization system.

### 2. Dataset Collection
GTFS datasets were organized in the project's `dataset` directory. The collected datasets cover 10 dataset folders representing transit systems or feeds associated with different locations.

The datasets contain public transit information such as stops, routes, trips, stop times and service calendars, depending on the files available in each feed.

### 3. Understanding the GTFS Structure
The main GTFS files examined during dataset preparation were:

- **stops.txt:** Contains stop IDs, names and geographic coordinates.
- **routes.txt:** Contains route IDs, route names and route types.
- **trips.txt:** Connects trips to routes and service IDs.
- **stop_times.txt:** Contains scheduled arrival and departure times at stops for each trip.
- **calendar.txt:** Defines the days and date ranges when services operate, when available.

These files provide the foundational data required to analyze transit schedules and construct route-related features.

### 4. Dataset Inventory
The following report was generated to record dataset inventory information:

`processed_data/week1_dataset_inventory.csv`

The inventory supports the identification and organization of available transit datasets and their relevant GTFS files.

### 5. Data Quality Assessment
A data quality report was generated:

`processed_data/week1_data_quality_report.csv`

The project’s quality checks examined important GTFS consistency issues, including:

- Duplicate stop, route and trip IDs.
- References to stops, routes or trips that do not exist.
- Missing stop coordinates.
- Trips without corresponding stop-time records.

These checks help identify structural inconsistencies that could affect subsequent data processing and route analysis.

### 6. Validation Results
The earlier quality-check results for the examined GTFS feeds showed:

- No duplicate stop, route or trip IDs in the feeds checked.
- No unknown stop, route or trip references in the feeds checked.
- No missing stop coordinates in the feeds checked.
- No trips without stop-time records in the feeds checked.

These results apply to the feeds examined by the validation script; they should not be interpreted as proof that every possible GTFS issue has been eliminated.

### 7. Week 1 Deliverables
The following artifacts were generated or maintained as part of the initial dataset preparation:

1. `processed_data/week1_dataset_inventory.csv`
2. `processed_data/week1_data_quality_report.csv`
3. Organized GTFS datasets under the `dataset` directory.
4. Dataset validation scripts used to inspect GTFS consistency.

### 8. Outcome
Week 1 established the dataset foundation for RouteRanker. The inventory and quality reports helped organize the available transit data and assess its structural consistency before cleaning, feature engineering and exploratory data analysis.

### 9. Next Steps
The next stage focuses on preparing the data for analysis, generating route-level features, extracting time-based information from scheduled trips and examining transit patterns across the available datasets.

**Note:** GTFS schedules describe planned transit operations. They do not, by themselves, provide actual passenger counts or measured passenger demand.