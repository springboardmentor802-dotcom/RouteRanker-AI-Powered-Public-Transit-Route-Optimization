<div align="center">

# RouteRanker
## AI-Powered Public Transit Route Optimization

**Exploring public transport routes, trips, stops, and scheduled activity through data analysis.**

</div>

---

## 📌 Project Overview

RouteRanker is a project focused on analyzing public transport GTFS data. It brings together route, trip, stop, timetable, agency, and service-calendar information to study scheduled service patterns, route coverage, and potential overlap between routes.

The work documented so far includes data collection, loading, data-quality checks, automated profiling, feature engineering, and exploratory data analysis (EDA).

## 🗺️ Dataset Sources

The project summary report lists these original public transport data sources:

| Dataset | Source / Description | Original source |
|---|---|---|
| Delhi Bus GTFS | Delhi bus route and timetable information | [Ethan C. GitHub Pages](https://ethanc8.github.io/delhi-gtfs/bus.zip) |
| Mumbai GTFS | Bus operators including BEST, TMT, and KDMT in Mumbai and surrounding regions | [Croyla GitHub Repository](https://github.com/croyla/mumbai-gtfs/raw/refs/heads/main/gtfs.zip) |
| Telangana GTFS | Telangana State Road Transport Corporation (TGSRTC) public transport information | OpenCity Data Portal / Mobility Database |
| Andhra Pradesh GTFS | APSRTC public transport schedule information | [Neo2308 GitHub Repository](https://github.com/Neo2308/apsrtc-gtfs/raw/refs/heads/main/gtfs/gtfs.zip) |
| Pune GTFS | Pune public transport feed record linked through Mobility Database | [Mobility Database feed record](https://mobilitydatabase.org/feeds/gtfs/mdb-3137) |

## 📁 Project Structure

```text
AI_RouteRanker/
├── reports/                       # Generated EDA / profiling reports
├── datasets/                      # Project datasets
├── DATA/                           # Additional data directory 
├── AI_ROUTERANKER.ipynb             # Main analysis notebook
├── README.md                        # Project 
├── SUMMARY REPORT.docx              # Summary report 
└── AI_RouteRanker – AI-Powered
    └── Public Transit Route Optimization.pdf
                                    # Project PDF 
```

## 🧱 GTFS Files Used

| File | Contents |
|---|---|
| `agency.txt` | Transport agency IDs, names, website URLs, contact details, and time zones |
| `calendar.txt` | Service schedules, operating weekdays, and start/end dates |
| `fare_attributes.txt` | Fare IDs, prices, currencies, and payment-related information |
| `fare_rules.txt` | Rules connecting fare information with routes, zones, or services |
| `feed_info.txt` | Dataset publisher, language, validity dates, version, and contact details |
| `routes.txt` | Route IDs, route names, route types, and operating agencies |
| `shapes.txt` | Geographic coordinates describing public transport route paths |
| `stop_times.txt` | Scheduled arrival/departure times and stop sequence for each trip |
| `stops.txt` | Stop IDs, names, latitude, and longitude |
| `trips.txt` | Trip information linked to routes, service schedules, and route shapes where available |

## 📊 Dataset Snapshot

The summary report records the following dimensions for the main datasets:

| Dataset | Rows | Columns |
|---|---:|---:|
| Routes | 8,287 | 15 |
| Trips | 246,422 | 12 |
| Stop Times | 7,997,381 | 19 |
| Stops | 34,482 | 17 |
| Calendar | 5 | 11 |
| Agency | 9 | 10 |

##  Data Loading and Validation

### Loading mixed-type data

During loading, Pandas reported mixed-type warnings for some columns in the trips, stop-times, and stops tables. The report's solution was to load the values as strings and disable chunk-based type inference:

```python
import pandas as pd

routes = pd.read_csv("routes.txt", dtype=str, low_memory=False)
trips = pd.read_csv("trips.txt", dtype=str, low_memory=False)
stop_times = pd.read_csv("stop_times.txt", dtype=str, low_memory=False)
stops = pd.read_csv("stops.txt", dtype=str, low_memory=False)
calendar = pd.read_csv("calendar.txt", dtype=str, low_memory=False)
agency = pd.read_csv("agency.txt", dtype=str, low_memory=False)

print("All files loaded successfully!")
```

This changes how Pandas loads the data; it does not modify the original text files.

### Duplicate checks

The report recorded **zero duplicate full rows** in each of these tables:

- Routes
- Trips
- Stop Times
- Stops
- Calendar
- Agency

### Identifier and relationship checks

| Check | Result |
|---|---:|
| Unique route IDs reported | 8,079 |
| Unique trip IDs reported | 246,422 |
| Unique stop IDs reported | 30,828 |
| Trip route IDs missing from Routes | 0 |
| Stop-time trip IDs missing from Trips | 0 |
| Stop-time stop IDs missing from Stops | 0 |

The report's validation checks found no missing references in the tested route–trip, trip–stop-time, and stop–stop-time relationships. The `source_dataset` field should be retained when grouping or joining records from different feeds because identifiers can overlap between sources.

## 🔎 Key Data-Quality Findings

### Routes

- The dataset contains 8,287 records and 15 columns.
- Approximately 51% of cells are missing in the profiling report.
- `route_desc`, `route_url`, `route_color`, and `route_text_color` are completely missing.
- `route_type` has value `3` in all 8,287 records and therefore has no variation in this combined table.

**Impact:** Missing fields limit route-description and styling analysis. Whether constant `route_type` should be removed depends on the project's analysis needs.

### Trips

- The dataset contains 246,422 records.
- `block_id` is 100% missing.
- `trip_short_name` is approximately 81.8% missing.
- `shape_id` is approximately 94.7% missing.
- `trip_headsign` is approximately 54.5% missing.

**Impact:** Some trip-level comparisons may be incomplete. High missingness should be considered before selecting features; fields should not be removed automatically without checking their usefulness.

### Stops

- The dataset contains 34,482 records.
- `stop_id` has 30,828 distinct values, fewer than the total number of rows.
- `stop_url`, `parent_station`, `level_id`, `platform_code`, and `stop_access` are completely missing.

**Impact:** Stop IDs should be considered alongside `source_dataset` when joining records. Missing station-related fields limit some station-level analyses.

### Agency and Calendar

- The agency dataset contains 9 records and has missing contact and fare-related information.
- `agency_fare_url` is completely missing.
- The calendar dataset contains 5 records.
- The profiling report shows all seven weekday columns as constant `1`.

**Impact:** Contact and fare analysis is limited. Calendar records and weekday flags need validation before conclusions about service days are drawn.

## 🛠️ Feature Engineering

Feature engineering creates useful variables from existing data to support analysis.

| Feature / DataFrame | Work performed | Impact recorded in the report |
|---|---|---|
| `hour` | Extracted the hour from `arrival_time` | Helps analyze scheduled transit activity by hour |
| `hourly_activity` | Counted scheduled stop-time records for each hour | Helps identify periods of high or low scheduled activity |
| `trip_frequency` | Counted unique trips using `source_dataset` and `route_id` | Helps compare scheduled trip counts across routes |
| `stops_per_trip` | Counted unique stops using trip and stop IDs | Helps measure stop coverage for each trip |
| `calendar_new` | Created Boolean `weekday` and `weekend` columns from the service calendar | Simplifies weekday/weekend analysis; current output shows both indicators as `True` for all five records, so this needs validation |
| `route_profile` | Combined route details with trip counts and unique-stop counts, using feed and route identifiers | Provides a consolidated dataset for route comparison and ranking |

### Route profile analysis and validation

The report describes analysis of average and maximum trip counts and stop counts across routes, including routes with the highest number of unique stops.

Validation included checking route names, missing short names, profile size, and duplicate route keys.

- Route profile records: **7,793**
- Duplicate `(source_dataset, route_id)` keys: **0**

**Impact:** These checks help verify the consistency of the engineered route-level dataset.

## Detailed Analysis: Telangana Route 219

The summary report records the following analysis for Telangana Route 219:

| Measure | Result |
|---|---:|
| Trips analyzed | 2,087 |
| Average stops per trip | 31.56 |
| Median stops per trip | 37 |
| Minimum stops per trip | 2 |
| Maximum stops per trip | 68 |

The report notes that most trips fall around 33–42 stops.

**Impact:** This shows variation in stop coverage among trips associated with the same route. Stop count alone does not measure distance or travel time.

##  Hourly Scheduled Stop Activity

The EDA report records these overall peaks:

| Hour | Scheduled stop events |
|---:|---:|
| 8 | 490,941 |
| 9 | 487,139 |

The analysis describes activity rising sharply from hour 5 to hour 8 and declining after hour 20.

**Impact:** The schedule indicates high morning activity in the analyzed data. These values represent scheduled stop events, not passenger counts.

### Peak hour by dataset

| Dataset | Reported peak hour |
|---|---:|
| Delhi | 9 |
| Pune | 9 |
| Mumbai | 8 |
| Telangana | 19 |
| Andhra Pradesh | 22 |

The report notes that Andhra Pradesh has a much lower total event count. Time formats and feed coverage should be validated before interpreting late peaks. GTFS hours beyond 23 may represent extended service times rather than ordinary clock hours.

##  Route Overlap

Routes are compared within the same source dataset using unique stop IDs. Pune Routes **231 and 233A** were examined for shared-stop patterns.

**Impact:** High shared-stop percentages can identify route pairs for further review. Overlap alone does not prove that routes are duplicates or inefficient; direction, stop order, schedules, and route purpose must also be checked.

## 📉 Low Scheduled Trip Counts

The notebook identifies the ten routes with the lowest scheduled trip counts in each source dataset.

**Impact:** These routes can be flagged for schedule review. A low scheduled trip count does not prove low passenger demand.

## Geographical Stop Density

Latitude and longitude are used to create separate stop-density heatmaps for each dataset.

**Impact:** Heatmaps show where recorded stops are geographically concentrated and may reveal clusters or areas with fewer stops. Stop density alone does not measure accessibility, passenger demand, or service quality.

##  Automated EDA Reports

YData Profiling reports were generated for the following principal datasets:

- Routes
- Trips
- Stops
- Calendar
- Agency

The report also records successful generation of five reports for engineered datasets.

These reports help inspect missing values, distributions, unusual values, and possible correlations.

##  Data Limitations

The summary report identifies several limits that matter when interpreting the findings:

- The analysis primarily uses GTFS schedule data.
- Passenger counts and actual travel-time measurements have not been established by these findings.
- Missing optional fields may limit some comparisons.
- Stop IDs may repeat across source datasets; feed context should be retained during joins and grouping.
- Calendar weekday flags need validation.
- High route overlap should be investigated alongside direction, stop order, schedule, and route purpose.
- Low scheduled trip counts do not establish low passenger demand.
- Stop density does not directly establish accessibility, demand, or service quality.

Conclusions should therefore focus on **scheduled service patterns and route data** rather than claims about actual passenger demand, congestion, or real-world travel efficiency.

## 📚 Dataset References

- [Delhi Bus GTFS — Ethan C. GitHub Pages](https://ethanc8.github.io/delhi-gtfs/bus.zip)
- [Mumbai GTFS — Croyla GitHub Repository](https://github.com/croyla/mumbai-gtfs/raw/refs/heads/main/gtfs.zip)
- Telangana GTFS — OpenCity Data Portal / Mobility Database reference, as recorded in the summary report
- [Andhra Pradesh GTFS — Neo2308 GitHub Repository](https://github.com/Neo2308/apsrtc-gtfs/raw/refs/heads/main/gtfs/gtfs.zip)
- [Pune GTFS — Mobility Database](https://mobilitydatabase.org/feeds/gtfs/mdb-3137)

---

<div align="center">

**RouteRanker — Data collection • Feature engineering • EDA**

</div>
