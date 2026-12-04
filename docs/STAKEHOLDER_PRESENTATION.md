# RouteRanker: Stakeholder Executive Presentation
## AI-Powered Public Transit Route Optimization Dashboard

**Project:** RouteRanker – AI-Powered Public Transit Route Optimization  
**Intern / Student:** Pranay  
**Internship Program:** Infosys Springboard  
**Dataset:** Hyderabad TGSRTC General Transit Feed Specification (GTFS)  
**Audience:** Municipal Transit Authorities, Bus Operators & Urban Planning Executives  

---

## Slide 1: Executive Summary & Project Purpose

### Challenge
Urban transit authorities in major Indian metropolitan regions operate extensive scheduled bus networks under challenging traffic conditions. Without systematic data-driven analytics, duplicate routes lead to fleet deadheading, excessive commuter wait times, and unbalanced route utilization.

### Solution
**RouteRanker** is an AI-powered route optimization and transit intelligence suite. By ingesting standard General Transit Feed Specification (GTFS) data, RouteRanker applies **unsupervised clustering**, **supervised classification**, and a **rule-based multi-criteria recommendation engine** to identify bottlenecks, consolidate overlapping corridors, bifurcate ultra-long lines, and optimize vehicle dispatching.

---

## Slide 2: Fleet Overview & Executive KPIs

![Overview Dashboard](screenshots/01_overview_dashboard.png)

### Key Fleet Statistics:
- **1,031** Active Bus Transit Routes
- **44,892** Scheduled Daily Bus Trips
- **5,028** Geo-referenced Bus Stops
- **21.4 km/h** Mean Scheduled Commercial Operating Speed
- **14.2 min** Average Peak-Hour Commuter Headway

### Utilization Proxy Breakdown:
- **Balanced Routes (48.8%, 503 routes)**: Stable, moderate scheduled service matching standard transit guidelines.
- **Underutilized Routes (26.1%, 269 routes)**: Infrequently scheduled peripheral or deadhead routes requiring service rationalization.
- **Overcrowded Service Corridors (25.1%, 259 routes)**: High-frequency arterial trunks requiring frequency reinforcement and split express corridors.

---

## Slide 3: GTFS Timetable Ingestion & Schema Auditing

![GTFS Upload Interface](screenshots/02_gtfs_upload.png)

### Capabilities:
- Drag-and-drop ingestion of standard GTFS text tables (`routes.txt`, `trips.txt`, `stops.txt`, `stop_times.txt`, `calendar.txt`).
- Automated header verification and mandatory column integrity checks.
- Instant profiling of missing values, duplicate entries, row counts, and file size metrics.
- Ingestion readiness badge alerting operators to any incomplete transit feed dependencies.

---

## Slide 4: Unsupervised Route Clustering & Outlier Detection

![Route Clustering](screenshots/03_route_clustering.png)

### Machine Learning Insights:
- **K-Means Clustering ($K=3$)**:
  - **Arterial Trunks (High Utilization)**: High-frequency central corridors (mean 146.5 trips/day).
  - **Radial Corridors (Moderate Utilization)**: Standard suburban-to-core transit routes (mean 14.2 trips/day).
  - **Feeder Lines (Low Utilization)**: Peripheral connecting and local shuttle services (mean 1.8 trips/day).
- **DBSCAN Anomaly Detection ($\varepsilon=1.35, \text{MinPts}=5$)**:
  - Detected **46 operational outlier routes (5.58%)** with extreme trip volumes (e.g. Route 219 with 2,087 trips) or excessive stop coverage (e.g. Route 229P with 124 stops).

---

## Slide 5: Model Predictions & Real-Time Inference Sandbox

![Model Predictions](screenshots/04_model_predictions.png)

### Classification Benchmark:
- **Algorithms Evaluated**: Random Forest Classifier vs. XGBoost Classifier.
- **Performance**: 100.0% validation accuracy and macro F1 score across 207 holdout test routes.
- **Top Operational Drivers**: `total_trips`, `scheduled_service_frequency`, `afternoon_service_count`, and `morning_service_count`.
- **Interactive Sandbox**: Transit planners can input hypothetical route parameters to test predictions in real-time.

---

## Slide 6: Actionable Route Optimization Proposals

![Route Optimization Recommendations](screenshots/05_route_optimization.png)

### Optimization Strategy Breakdown (602 Total Proposals):
1. **Route Merging (25 Route Pairs)**:
   - Identifies corridors with Jaccard stop overlap $\ge 60\%$ or $\ge 25$ shared stops.
   - Consolidates redundant scheduling into unified high-frequency trunk lines.
2. **Route Splitting (572 Routes)**:
   - Flags routes with $\ge 80$ stops or duration $\ge 120$ minutes.
   - Bifurcates ultra-long lines into Express Arterials and Local Feeder loops to prevent schedule delay cascading.
3. **Frequency Adjustments**:
   - Reallocates deadhead capacity from low-demand feeders into high-demand peak commuter corridors.

---

## Slide 7: Simulated Before vs. After Impact

![Scenario Comparison](screenshots/06_scenario_comparison.png)

### Measurable Simulated Operational Improvements:
- **Peak-Hour Commuter Headway**: Reduced by **$21.8\%$** (from 14.2 min down to **11.1 min**).
- **Network-Wide Average Headway**: Reduced by **$11.8\%$** (from 23.7 min down to **20.9 min**).
- **Average Journey Duration**: Decreased by **$15.0\%$** (from 60.1 min down to **51.1 min**).
- **Commercial Operating Speed**: Increased by **$6.5\%$** (from 21.4 km/h up to **22.8 km/h**).
- **Redundant Overlapping Corridors**: Decreased by **$3.2\%$** ($-618$ overlapping pairs).

> **Methodological Note:** All simulated metrics represent scheduled capacity and network topology indicators derived from timetable data, not live GPS congestion or passenger ticket taps.

---

## Slide 8: Data Governance & Export Center

![Reports and Downloads](screenshots/07_reports_and_downloads.png)

### Operational Deliverables:
- Single-click CSV data export for municipal review and transit authority deployment.
- Seamless integration with municipal GIS platforms and scheduling software.
- Full compliance with GTFS open data governance and reproducibility standards.

