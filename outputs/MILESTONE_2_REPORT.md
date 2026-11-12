# RouteRanker: Milestone 2 Technical Report (Weeks 3–4)
## Exploratory Data Analysis, Transit Network Profiling, and Machine Learning Data Preparation

**Project:** RouteRanker – AI-Powered Public Transit Route Optimization  
**Intern / Student:** Pranay  
**Internship Program:** Infosys Springboard  
**Dataset:** Hyderabad TGSRTC General Transit Feed Specification (GTFS)  
**Data Source:** Open Data Telangana (`telangana_opendata_gtfs_tgsrtc_08_february_2026.zip`)  
**Scope:** Milestone 2 (Week 3: Exploratory Data Analysis & Week 4: Data Preprocessing & ML Dataset Preparation)  

---

## 1. Executive Summary & Milestone 2 Overview

Milestone 2 advances the RouteRanker project from basic data ingestion (Milestone 1) to **comprehensive exploratory data analysis, spatial-temporal service profiling, data sanitation, feature engineering, and leak-free machine learning dataset preparation**.

Operating strictly on the authentic **Hyderabad Telangana State Road Transport Corporation (TGSRTC)** GTFS feed, this milestone evaluated:
1. **1,031 transit routes**, **44,892 scheduled bus trips**, **5,028 physical bus stops**, and **1,132,807 arrival/departure stop-time records**.
2. **Diurnal service patterns across a 24-hour cycle**, establishing peak operating windows, midday service baselines, and early morning / late night service troughs.
3. **Corridor overlap using Jaccard Similarity**, quantifying shared physical stop infrastructure across 89,724 pairwise route combinations.
4. **Scheduled service scarcity & underutilization**, detecting 245 feeder/specialized candidate routes with limited stop coverage and low timetable frequency.
5. **Data Cleaning & Schema Hardening**, removing referential orphan records, validating Hyderabad geographic bounding box coordinates, and enforcing typed schemas.
6. **Feature Engineering**, generating 17 route-level operational, temporal, and spatial descriptors.
7. **Leak-Free Partitioning & Normalization**, producing unscaled and scaled clustering and classification datasets with an 80:20 train-validation split and isolated `StandardScaler` / `MinMaxScaler` fittings.

```mermaid
flowchart TD
    A["Raw TGSRTC GTFS Data<br/>(routes, trips, stops, stop_times)"] --> B["Data Ingestion & Integrity Audit<br/>(data_loader.py, inspector.py)"]
    B --> C["Week 3: Exploratory Data Analysis<br/>(eda.py, route_analysis.py, route_overlap.py)"]
    C --> C1["Diurnal Windows & Peak Analysis<br/>(peak_hour_analysis.csv)"]
    C --> C2["Route Frequency & Coverage<br/>(route_frequency_analysis.csv)"]
    C --> C3["Jaccard Overlap Matrix<br/>(route_overlap_analysis.csv)"]
    C --> C4["Underutilization Candidates<br/>(underutilized_route_candidates.csv)"]
    C --> D["12 Publication-Quality Visualizations<br/>(outputs/eda/visualizations/)"]
    B --> E["Week 4: Data Cleaning & Preprocessing<br/>(data_preprocessing.py)"]
    E --> F["Cleaned Core Tables<br/>(data/processed/cleaned_*.csv)"]
    F --> G["Feature Engineering<br/>(feature_engineering.py)"]
    G --> H["ML Dataset Preparation<br/>(dataset_preparation.py)"]
    H --> H1["Clustering Dataset<br/>(clustering_dataset.csv)"]
    H --> H2["Classification Dataset<br/>(classification_dataset.csv)"]
    H --> I["Leak-Free 80:20 Train/Val Split<br/>+ StandardScaler / MinMaxScaler"]
    I --> J["Ready for Milestone 3 AI Modeling<br/>(K-Means, DBSCAN, Classifier)"]
```

---

## 2. Week 3: Exploratory Data Analysis (EDA) Activities

### 2.1 Dataset Scale & Inventory

The table below summarizes the verified structural inventory of the Hyderabad TGSRTC GTFS dataset:

| GTFS Table | Records (Rows) | Attributes (Cols) | Missing Values (%) | Duplicates (%) | Operational Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `routes.txt` | **1,031** | 4 | 0.00% | 0.00% | Cataloged bus route lines across Greater Hyderabad |
| `trips.txt` | **44,892** | 5 | 0.00% | 0.00% | Distinct individual scheduled bus journeys |
| `stop_times.txt` | **1,132,807** | 6 | 0.00% | 0.00% | Scheduled arrivals & departures for all stop events |
| `stops.txt` | **5,028** | 6 | 0.00% | 0.00% | Physical bus stops with latitude & longitude |
| `calendar.txt` | **1** | 10 | 0.00% | 0.00% | Operating service calendar (`MTWTFSS`: Mon–Sun active) |
| `agency.txt` | **1** | 5 | 0.00% | 0.00% | Transit operator metadata (TGSRTC, Asia/Kolkata) |
| `feed_info.txt` | **1** | 8 | 0.00% | 0.00% | Open Data Telangana metadata & version info |

#### Key Distributional Statistics:
- **Trips per Route:** Mean = **43.54**, Median = **8.00**, Min = **1**, Max = **2,087**, 25th Percentile = **2.00**, 75th Percentile = **32.00**.
- **Stops per Trip:** Mean = **25.23**, Median = **25.00**, Min = **2**, Max = **79**.
- **Stops per Route:** Mean = **38.92**, Median = **36.00**, Min = **2**, Max = **124**.
- **Calendar Validity:** Continuous schedule valid across all seven days of the week (`MTWTFSS`).

---

### 2.2 High-Service-Activity Diurnal Time Windows

GTFS departure times were extracted across all 44,892 trips. Because GTFS schedules represent continuous transit operations, timestamps can exceed 24:00:00 (e.g. 25:15:00 corresponds to 1:15 AM on the subsequent day). Timestamps were parsed into both continuous schedule minutes and normalized diurnal hours ($h \pmod{24}$) to construct the 24-hour service activity profile.

```
       TGSRTC Diurnal Service Distribution (Scheduled Trips by Hour)
 Trips
  3,000 |                  ▄▄  ▄▄  ▄▄  ▄▄  ▄▄  ▄▄
  2,500 |              ▄▄  ██  ██  ██  ██  ██  ██  ▄▄
  2,000 |          ▄▄  ██  ██  ██  ██  ██  ██  ██  ██  ▄▄
  1,500 |      ▄▄  ██  ██  ██  ██  ██  ██  ██  ██  ██  ██
  1,000 |      ██  ██  ██  ██  ██  ██  ██  ██  ██  ██  ██  ▄▄
    500 |  ▄▄  ██  ██  ██  ██  ██  ██  ██  ██  ██  ██  ██  ██  ▄▄
      0 |--██--██--██--██--██--██--██--██--██--██--██--██--██--██--▄▄--
        04  05  06  07  08  09  10  11  12  13  14  15  16  17  18  19  20  21  22  23
```

#### Diurnal Service Breakdown:

| Service Period | Diurnal Hours | Scheduled Trips | Percentage (%) | Mean Trips / Hour | Operational Characteristic |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Early Morning** | 04:00 – 06:59 | **4,449** | 9.91% | 1,483.0 | Depot rollouts and suburban worker early shifts |
| **Morning Peak** | 07:00 – 10:59 | **10,391** | 23.15% | 2,597.8 | Inbound commuter rush to commercial & IT hubs |
| **Midday / Afternoon** | 11:00 – 15:59 | **13,298** | 29.62% | 2,659.6 | High continuous baseline service & school departures |
| **Evening Peak** | 16:00 – 19:59 | **11,131** | 24.80% | 2,782.8 | Outbound return commute, suburban dispersals |
| **Night / Low Activity** | 20:00 – 03:59 | **5,623** | 12.53% | 702.9 | Service wind-down, skeleton night routes |

#### Peak vs. Non-Peak Metrics:
- **Designated Peak Hours (8 hours):** Morning (07:00–10:59) and Evening (16:00–19:59).
- **Peak Scheduled Trips:** **21,522 trips** (**47.94%** of total daily operations concentrated in 33.3% of the day).
- **Non-Peak Scheduled Trips (16 hours):** **23,370 trips** (**52.06%**).
- **Peak Service Intensity:** **2,690.25 trips/hour** vs. Non-Peak **1,460.62 trips/hour** (**1.84x peak concentration ratio**).
- **Busiest Operating Hour:** **15:00 (3:00 PM)** with **2,968 trips**, closely followed by **14:00 (2,961 trips)** and **07:00 (2,891 trips)**.

---

### 2.3 Route Usage & Service Patterns

Route trip frequencies exhibit severe right-skewness: a small core of high-frequency trunk lines provides the vast majority of transport capacity, while a long tail of feeder lines operates only a handful of trips daily.

#### Top 10 High-Frequency Trunk Routes in Hyderabad:

| Route ID | Route Long Name | Total Scheduled Trips | Unique Stops | Avg Stops / Trip | Service Tier |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `219` | Route 219 | **2,087** | 56 | 32.5 | High Scheduled Service |
| `300` | Route 300 | **1,314** | 73 | 43.1 | High Scheduled Service |
| `10H` | Route 10H | **1,161** | 41 | 37.8 | High Scheduled Service |
| `8A` | Route 8A | **783** | 27 | 25.2 | High Scheduled Service |
| `299X` | Route 299X | **771** | 16 | 13.9 | High Scheduled Service |
| `216` | Route 216 | **676** | 47 | 37.6 | High Scheduled Service |
| `279` | Route 279 | **635** | 68 | 49.2 | High Scheduled Service |
| `218` | Route 218 | **630** | 54 | 47.9 | High Scheduled Service |
| `290U` | Route 290U | **545** | 48 | 39.1 | High Scheduled Service |
| `195W` | Route 195W | **523** | 41 | 35.8 | High Scheduled Service |

#### Routes with Maximum vs. Limited Physical Stop Coverage:
- **Maximum Stops Served:** Route `229P` (124 stops), Route `229M` (123 stops), Route `229` (121 stops), Route `229G` (116 stops). These represent long-distance regional inter-district corridors connecting peri-urban Telangana to Secunderabad.
- **Limited Stop Coverage:** Route `299X` (16 stops), Route `189M` (7 stops), Route `8C` (8 stops). These are specialized point-to-point shuttle connections or short feeder spurs.

---

### 2.4 Route Overlap & Jaccard Similarity Analysis

To quantitatively assess corridor redundancy, pairwise Jaccard similarity indices and asymmetric stop containment percentages were computed:

$$J(R_A, R_B) = \frac{|S_A \cap S_B|}{|S_A \cup S_B|}, \quad \text{Containment}(R_A \subseteq R_B) = \frac{|S_A \cap S_B|}{|S_A|}$$

- **Total Overlapping Route Pairs:** **89,724 pairs** sharing at least one physical stop.
- **Highly Overlapping Pairs ($J \ge 0.40$ or Shared Stops $\ge 15$):** **19,402 pairs**.
- **Mean Pairwise Jaccard Similarity:** **0.1834** (Median: **0.1538**).
- **Maximum Jaccard Similarity:** **0.9545** (Routes `10K/L` and `10K/V`, sharing 42 out of 44 stops).

#### Top Overlapping Corridor Pairs:

| Route A | Route B | Shared Stops | Jaccard Similarity | Max Containment (%) | Corridor Type |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Route 10K/L** | **Route 10K/V** | 42 | **0.9545** | 97.7% | Branching Variant Corridor |
| **Route 10K/J** | **Route 10K/L** | 41 | **0.9318** | 97.6% | Branching Variant Corridor |
| **Route 10K/J** | **Route 10K/V** | 41 | **0.9318** | 97.6% | Branching Variant Corridor |
| **Route 218** | **Route 219** | 52 | **0.8966** | 96.3% | Major Trunk Corridor (Patancheru - Koti) |
| **Route 10H** | **Route 10H/J** | 38 | **0.8837** | 95.0% | Secunderabad - Kondapur Radial Corridor |

> **Critical Analytical Insight:** High route overlap must **not** be automatically categorized as operational waste. In public transit network planning, arterial corridors (such as the Patancheru–Koti corridor or Secunderabad–Mehdipatnam radial) naturally carry multiple converging lines to maintain high boarding frequencies and eliminate required passenger transfers.

---

### 2.5 Candidate Underutilized Routes

To identify candidates requiring operational reassessment, a multi-criteria scheduled scarcity index was formulated:
- Criterion 1: Total daily scheduled trips $\le 2$ (bottom quartile).
- Criterion 2: Total unique stops served $\le 25$.
- Criterion 3: Severe directional imbalance (operating exclusively in one direction).

A composite score was computed:

$$\text{Score} = 0.50 \cdot \left(1 - \frac{\text{Trips}}{\text{Trips}_{\max}}\right) + 0.30 \cdot \left(1 - \frac{\text{Stops}}{\text{Stops}_{\max}}\right) + 0.20 \cdot \mathbb{I}_{\text{one-way}}$$

- **Total Candidates Identified:** **245 routes**.
- **Top Candidates:** Route `107J` (1 trip, 2 stops, Score: **0.9935**), Route `107H` (1 trip, 2 stops, Score: **0.9935**), Route `211` (1 trip, 3 stops, Score: **0.9911**), Route `30` (1 trip, 4 stops, Score: **0.9886**).

> **Dataset Limitation Disclaimer:** These candidates reflect **scheduled service scarcity** within the GTFS timetable. They could represent specialized shift-worker shuttles, early morning depot deadheading runs, or rural community lifelines. In the absence of real passenger ticketing counts, low frequency cannot be equated with low passenger utility.

---

## 3. Visualizations Generated (Outputs Directory)

All 12 visualizations were generated and saved to `outputs/eda/visualizations/` as 300 DPI high-resolution figures:

| File Name | Chart Type | Key Insight Visualized |
| :--- | :--- | :--- |
| `01_hourly_trip_distribution.png` | Grouped Bar Chart | Diurnal trip departures by hour with operational period color shading |
| `02_hourly_service_activity.png` | Line & Area Chart | Continuous 24-hour service curve with shaded Morning & Evening peak zones |
| `03_peak_vs_nonpeak_comparison.png` | Comparative Bar Chart | Total trips and hourly service intensity (trips/hr) between Peak and Off-Peak |
| `04_top_bottom_route_frequency.png` | Horizontal Bar Chart | Direct visual contrast between top 10 trunk lines and bottom 10 feeder lines |
| `05_route_stop_coverage_comparison.png` | Horizontal Bar Chart | Stop coverage disparities (Max: 124 stops vs. Min: 2 stops) |
| `06_geographic_stop_density_heatmap.png` | Spatial Hexbin Heatmap | 2D stop concentration across Greater Hyderabad with major hub markers |
| `07_route_stop_distribution_heatmap.png` | 2D Hexbin Density | Log-density distribution of unique stops served vs. total scheduled trips |
| `08_hourly_service_activity_heatmap.png` | Matrix Heatmap | Scheduled trip density across service periods and diurnal hours |
| `09_route_hourly_service_heatmap.png` | Matrix Heatmap | Hour-by-hour operational intensity for the top 25 busiest transit corridors |
| `10_route_overlap_heatmap.png` | Symmetric Matrix Heatmap | Pairwise Jaccard similarity indices across top 25 high-frequency routes |
| `11_route_overlap_distribution.png` | Dual Histogram & KDE | Distribution of Jaccard similarity scores and co-served physical stops |
| `12_underutilized_routes_profile.png` | Scatter / Bubble Chart | Candidate underutilized routes plotted by trip scarcity and stop count |

---

## 4. Week 4: Data Preprocessing & ML Preparation

### 4.1 Data Cleaning & Referential Integrity Audit

Raw GTFS files were audited, cleaned, and exported to `data/processed/`:
1. **Missing Values:** No null values in primary key identifiers. Empty string attributes were standardized.
2. **Duplicate Elimination:** Enforced uniqueness on `route_id`, `stop_id`, `trip_id`, and composite primary keys `(trip_id, stop_sequence)`.
3. **Geographic Coordinate Validation:** All 5,028 stop coordinates were verified against the Greater Hyderabad bounding box ($16.0^\circ\text{N} \le \text{Lat} \le 19.0^\circ\text{N}, 77.0^\circ\text{E} \le \text{Lon} \le 80.5^\circ\text{E}$). Zero coordinate records were pruned or corrected.
4. **Referential Integrity:** 100% of trips reference valid route definitions; 100% of stop-time events reference valid trips and physical stops.

```json
{
  "routes_cleaned": 1031,
  "stops_cleaned": 5028,
  "trips_cleaned": 44892,
  "stop_times_cleaned": 1132807,
  "referential_integrity": "100% Passed"
}
```

---

### 4.2 Feature Engineering

To facilitate AI-powered route optimization in Milestone 3, 17 operational, temporal, and spatial features were engineered at the route level:

| Feature Name | Type | Description |
| :--- | :--- | :--- |
| `route_id` | String | Unique route identifier (preserved as business metadata) |
| `route_long_name` | String | Official route designation name |
| `route_id_encoded` | Integer | Categorical label encoding of route ID for machine learning |
| `total_trips` | Integer | Total scheduled journeys operated by route in timetable |
| `total_unique_stops` | Integer | Total physical bus stops served across all journeys |
| `average_stops_per_trip` | Float | Mean stop sequence length per trip |
| `first_departure_hour` | Integer | Earliest scheduled departure hour (0–23) |
| `last_departure_hour` | Integer | Latest scheduled departure hour (0–23) |
| `operating_span_hours` | Float | Span between first and last departure (hours) |
| `scheduled_service_frequency` | Float | Trips operated per hour of operating span |
| `morning_service_count` | Integer | Trips departing during Morning Peak (07:00–10:59) |
| `afternoon_service_count` | Integer | Trips departing during Midday (11:00–15:59) |
| `evening_service_count` | Integer | Trips departing during Evening Peak (16:00–19:59) |
| `night_service_count` | Integer | Trips departing during Night / Off-hours (20:00–06:59) |
| `peak_service_ratio` | Float | Ratio of peak departures to total trips |
| `route_coverage_km` | Float | Geodesic bounding box diagonal of all stops served ($km$) |
| `direction_balance_ratio` | Float | Ratio between Direction 0 and Direction 1 trips ($0.0$ to $1.0$) |

---

### 4.3 Feature Scaling & Leakage Prevention

Machine learning algorithms are sensitive to differences in feature magnitude. Two scaling strategies were applied:
1. **StandardScaler ($\mu=0, \sigma=1$):** Applied to continuous, unconstrained features (`total_trips`, `total_unique_stops`, `average_stops_per_trip`, `scheduled_service_frequency`, `operating_span_hours`, `morning_service_count`, `afternoon_service_count`, `evening_service_count`, `route_coverage_km`).
2. **MinMaxScaler ($[0, 1]$):** Applied to naturally bounded ratio indicators (`peak_service_ratio`, `direction_balance_ratio`).

#### Data Leakage Prevention Guarantee:
Both scalers were fitted **strictly on the 80% training partition**. The validation partition was transformed using the training parameters ($\mu_{\text{train}}, \sigma_{\text{train}}, \min_{\text{train}}, \max_{\text{train}}$). Fitted scalers were serialized to `data/processed/scalers/standard_scaler.joblib` and `minmax_scaler.joblib`.

---

### 4.4 Clustering & Classification Datasets

Two ML-ready datasets were constructed:

#### 1. Clustering Dataset (`clustering_dataset.csv`):
- **Purpose:** Unsupervised route profiling and network topology discovery (K-Means, DBSCAN, Hierarchical Clustering).
- **Attributes:** 14 columns (3 identifiers + 11 numerical features).
- **Records:** 1,031 routes.

#### 2. Classification Dataset (`classification_dataset.csv`):
- **Purpose:** Supervised route tier prediction and service level benchmarking.
- **Target Label:** `service_tier` and `service_tier_encoded`:
  - `High Scheduled Service` (Encoded: `2`): Total trips $\ge 32$ (75th percentile) $\to$ **259 routes (25.1%)**.
  - `Medium Scheduled Service` (Encoded: `1`): $3 \le \text{Total trips} < 32$ $\to$ **503 routes (48.8%)**.
  - `Low Scheduled Service` (Encoded: `0`): Total trips $\le 2$ (25th percentile) $\to$ **269 routes (26.1%)**.
- **Attributes:** 16 columns (3 identifiers + 11 numerical features + 2 target labels).

---

### 4.5 Train-Validation Split (80:20 Partition)

- **Split Ratio:** 80% Training (**824 routes**), 20% Validation (**207 routes**).
- **Reproducibility:** Seed fixed at `random_state = 42`.
- **Stratification:** Classification partitions were **stratified** on `service_tier_encoded` to guarantee identical class distributions across training and validation sets:
  - High Service: Train = **207**, Validation = **52** (Ratio: 4.0:1)
  - Medium Service: Train = **402**, Validation = **101** (Ratio: 4.0:1)
  - Low Service: Train = **215**, Validation = **54** (Ratio: 4.0:1)

---

## 5. Artifact & Deliverables Inventory

Every requested file was generated, validated, and saved within the project hierarchy:

```text
RouteRanker/
├── data/
│   ├── raw/                               # Raw GTFS feed text files (Week 1)
│   └── processed/                         # Cleaned & ML-ready datasets (Week 4)
│       ├── cleaned_routes.csv             (21.8 KB)
│       ├── cleaned_stops.csv              (500.0 KB)
│       ├── cleaned_trips.csv              (2,642.9 KB)
│       ├── cleaned_stop_times.csv         (45,844.7 KB)
│       ├── data_cleaning_audit.json       (1.2 KB)
│       ├── clustering_dataset.csv         (60.8 KB, 1031x14)
│       ├── classification_dataset.csv     (86.8 KB, 1031x16)
│       ├── train_clustering.csv           (48.8 KB, 824x14)
│       ├── validation_clustering.csv      (12.3 KB, 207x14)
│       ├── train_clustering_scaled.csv    (76.9 KB, 824x14)
│       ├── validation_clustering_scaled.csv (19.5 KB, 207x14)
│       ├── train_classification.csv       (69.3 KB, 824x16)
│       ├── validation_classification.csv  (17.7 KB, 207x16)
│       ├── train_classification_scaled.csv (97.6 KB, 824x16)
│       ├── validation_classification_scaled.csv (24.8 KB, 207x16)
│       ├── feature_metadata.json          (2.6 KB)
│       └── scalers/
│           ├── standard_scaler.joblib     (1.2 KB)
│           └── minmax_scaler.joblib       (1.0 KB)
├── notebooks/
│   ├── 01_week1_gtfs_exploration.ipynb   (Week 1)
│   ├── 02_week2_network_modeling.ipynb    (Week 2)
│   └── 03_exploratory_data_analysis.ipynb (Week 3–4 EDA & Preprocessing Walkthrough)
├── outputs/
│   ├── MILESTONE_2_REPORT.md              (This Comprehensive Technical Report)
│   └── eda/
│       ├── eda_summary.txt                (Executive Summary Text File)
│       ├── peak_hour_analysis.csv         (Hourly Trips & Peak Window Breakdown)
│       ├── route_frequency_analysis.csv   (Route-level Usage & Quartile Metrics)
│       ├── route_overlap_analysis.csv     (89,724 Pairwise Jaccard Similarities)
│       ├── underutilized_route_candidates.csv (245 Candidate Scarcity Routes)
│       └── visualizations/                (12 Publication-Quality 300 DPI PNGs)
│           ├── 01_hourly_trip_distribution.png
│           ├── 02_hourly_service_activity.png
│           ├── 03_peak_vs_nonpeak_comparison.png
│           ├── 04_top_bottom_route_frequency.png
│           ├── 05_route_stop_coverage_comparison.png
│           ├── 06_geographic_stop_density_heatmap.png
│           ├── 07_route_stop_distribution_heatmap.png
│           ├── 08_hourly_service_activity_heatmap.png
│           ├── 09_route_hourly_service_heatmap.png
│           ├── 10_route_overlap_heatmap.png
│           ├── 11_route_overlap_distribution.png
│           └── 12_underutilized_routes_profile.png
└── src/
    ├── __init__.py
    ├── data_loader.py                     (GTFS Ingestion)
    ├── inspector.py                       (Profiling & Integrity)
    ├── schedule_analyzer.py               (Headways & Speeds)
    ├── network_graph.py                   (NetworkX Topology)
    ├── visualizer.py                      (Week 1 Plots)
    ├── week2_visualizer.py                (Week 2 Plots)
    ├── eda.py                             (Week 3 Hourly & Diurnal Windows)
    ├── route_analysis.py                  (Week 3 Route Frequencies & Underutilization)
    ├── route_overlap.py                   (Week 3 Jaccard Similarity Matrix)
    ├── data_preprocessing.py              (Week 4 Cleaning Pipeline)
    ├── feature_engineering.py             (Week 4 Feature Construction)
    ├── dataset_preparation.py             (Week 4 Scaling & Train/Val Splits)
    └── run_milestone2_pipeline.py         (End-to-End Milestone 2 Pipeline Runner)
```

---

## 6. Crucial Limitations of GTFS Data

In strict compliance with academic and professional engineering integrity, the following dataset boundaries are emphasized:

1. **Scheduled Timetable vs. Real Ridership:** GTFS defines the *planned supply* of transit services (trips, stops, timetables). It does not contain passenger tap-in/tap-out data, APC (Automated Passenger Counting) figures, or revenue ticket counts.
2. **Scheduled Speed vs. Real-Time Traffic Delay:** Speeds derived from scheduled stop arrival times represent planned operating speeds ($5.4\text{ km/h}$ average across mixed traffic). They do not incorporate live GPS telemetry, road incidents, or weather delays.
3. **Route Scarcity vs. Route Inutility:** Routes designated as "underutilized candidates" operate few scheduled trips. This indicates low scheduled resource allocation, but could serve indispensable social welfare functions (e.g., student shuttles, medical clinic access). Field passenger surveys are required before modifying or terminating any service.
4. **Corridor Overlap vs. Redundancy:** Shared stops indicate high-density corridors. They should not be eliminated without passenger origin-destination (O-D) matrix evaluation.

---

## 7. Conclusion & Next Steps for Milestone 3

Milestone 2 has successfully prepared, cleaned, profiled, and partitioned the Hyderabad TGSRTC GTFS dataset. The resulting features and leak-free datasets provide a solid foundation for Milestone 3:

### Next Steps for Milestone 3 (Weeks 5–6):
1. **Unsupervised Route Clustering:** Train K-Means, DBSCAN, and Hierarchical Clustering models on `train_clustering_scaled.csv` to group routes into structural functional archetypes (Arterial Trunks, Radial Feeders, Peri-Urban Connectors, Specialized Spurs).
2. **Supervised Service Tier Classification:** Train Random Forest, Gradient Boosting (XGBoost/LightGBM), and Logistic Regression classifiers on `train_classification_scaled.csv` to evaluate route feature predictive importance.
3. **AI-Powered Multi-Criteria Route Ranking Engine:** Implement the core RouteRanker scoring formula combining frequency, coverage, connectivity, and headway stability to rank route performance.
4. **Interactive Streamlit Dashboard:** Deploy visual maps, route search tools, headway analyzers, and ranking scorecards.

