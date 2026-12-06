# RouteRanker



## AI-Powered Public Transit Route Analysis and Optimization



RouteRanker is a Python-based public-transit analysis project using General Transit Feed Specification (GTFS) schedule data and supplementary observed bus ticketing records.



**Current project scope: Delhi only.**



The project combines Delhi Transport Corporation (DTC) and Delhi Integrated Multi-Modal Transit System (DIMTS) GTFS data with October 2026 ticketing records. It examines scheduled service patterns, observed ticketing activity, passenger-count prediction, route characteristics, and potential schedule improvements.



RouteRanker is an analytical decision-support prototype. It does not claim that proposed schedule changes have been implemented or that operational improvements have been measured.



## Live dashboard

**Open the deployed Delhi dashboard:**

https://routeranker-delhi-dashboard-xsujcbg6n8fb2z9aymhsgu.streamlit.app/

**Deployment repository:**

https://github.com/KNikithaGoud/RouteRanker-Delhi-Dashboard

---
## Project objectives
- Validate Delhi GTFS routes, trips, stops, service calendars, and stop-time relationships.

- Generate route-level features from scheduled service data.

- Match observed ticketing route labels to GTFS route patterns.

- Analyse ticketing activity by route, date, and hour.

- Evaluate passenger-count prediction using observed ticketing records.

- Classify routes by GTFS-derived scheduled-service intensity.

- Identify low-frequency routes for further investigation.

- Explore hypothetical schedule adjustments and route-pattern relationships.

- Present findings through an interactive Streamlit dashboard.



## 1. Dataset overview



### Delhi GTFS data



The primary bus feed combines DTC and DIMTS records.



| Component | Validated count |

|---|---:|

| Routes | 2,403 |

| Trips | 89,393 |

| Stops | 10,559 |

| Stop-time events | 3,724,320 |

| Service calendar entries | 1 service ID |



The audited feed contains `calendar.txt`. The files `calendar_dates.txt` and `shapes.txt` were not present.



GTFS represents published scheduled service. It does not independently prove that every scheduled trip operated.



### Observed ticketing data



Source: `external_data/delhi_ticketing_oct2026/October-Delhi.csv`



Coverage: 1–31 October 2026.



| Measure | Count |

|---|---:|

| Raw ticket records | 2,559,899 |

| Raw recorded passengers | 2,753,606 |

| Uniquely mapped ticket records | 1,044,671 |

| Passengers in uniquely mapped records | 1,123,642 |

| Uniquely mapped GTFS route patterns | 969 |

| Unmatched route-label rows | 885 |

| Ambiguous route-label rows | 405 |



Approximately **40.8% of source ticket records** were uniquely mapped to GTFS route patterns. The mapping includes 573 DTC and 396 DIMTS routes.



These figures describe the mapping process, not complete network-wide passenger coverage. Unmatched and ambiguous records are not treated as confirmed route matches.



Ticketing records represent recorded transactions and passenger counts in the supplied source. They should not be interpreted as a complete census of passenger boardings, vehicle occupancy, or overcrowding.



## 2. Passenger-count modelling



The passenger-count modelling workflow is implemented in:



`scripts/train_delhi_passenger_demand.py`



The prediction target is `recorded_passengers`, using rows with observed ticketing data.



The model uses a time-based split:



| Split | Period | Rows |

|---|---|---:|

| Training | October 1–24, 2026 | 149,726 |

| Testing | October 25–31, 2026 | 45,064 |



Only 9 test observations from 8 routes were unseen during training. This is too small to establish reliable generalization to unseen routes.



### Model evaluation



| Model | MAE | RMSE | R² |

|---|---:|---:|---:|

| Route-hour baseline | 2.4599 | 4.3484 | 0.7587 |

| Weekday-weekend calendar baseline | 2.3366 | 3.9829 | 0.7976 |

| Random Forest | 3.0990 | 5.3999 | 0.6279 |

| XGBoost | 3.3480 | 6.4774 | 0.4646 |



The weekday-weekend calendar baseline performed best among the evaluated approaches. The tested machine-learning models did not outperform that baseline on the reported test split.



The results indicate that historical route, hour, and weekday/weekend patterns provide a useful baseline for predicting recorded passenger counts in the observed ticketing data. They do not establish complete passenger demand across Delhi or predict actual vehicle occupancy.



## 3. Scheduled-service intensity classification



A separate classification experiment groups routes by **scheduled-service intensity**, not passenger demand.



The target variable is:



`mean_scheduled_trips_per_active_service_day`



The Low, Medium, and High class boundaries were derived from training-data quantiles.



| Boundary | Value |

|---|---:|

| 33rd percentile | 14 scheduled trips |

| 67th percentile | 38 scheduled trips |



### XGBoost classification results



| Metric | Result |

|---|---:|

| Accuracy | 53.01% |

| Balanced accuracy | 52.52% |

| Macro F1 | 52.28% |



This is an exploratory classification result. The classes describe a GTFS-derived measure of scheduled-service intensity. They must not be interpreted as passenger-demand categories or proof of actual operating frequency.



## 4. Route screening and schedule simulation



The Delhi route-screening workflow identified 200 low-frequency candidate routes for further investigation.



A schedule-only simulation evaluated 169 candidates by adding one hypothetical scheduled departure per day. Thirty-one candidates were excluded because they had only one scheduled departure and could not be evaluated using the simulation method.



For the 169 simulatable candidates, the median maximum scheduled gap changed from 280 minutes to 175 minutes in the hypothetical scenario.



This is a timetable simulation, not an operational intervention. It does not demonstrate that additional buses or drivers are available, that the changes are operationally feasible, or that passengers experienced shorter waits.



Route merge and split investigations are analytical reviews of route patterns. They do not represent approved or implemented service changes.



## 5. Ticketing and schedule comparison



The date-aware route-hour comparison contains 442,233 rows.



| Comparison category | Rows |

|---|---:|

| Schedule and ticketing both available | 166,655 |

| Schedule available only | 247,443 |

| Ticketing available, schedule unavailable | 28,135 |



The ticketing-without-schedule category covers 694 routes, 101,556 ticket records, and 109,332 recorded passengers.



These records are retained as a distinct evidence category rather than being treated as matched scheduled departures.



## 6. Streamlit dashboard



The dashboard in `app.py` presents the Delhi analysis, including:



- GTFS and ticketing coverage

- Route-level ticketing summaries

- Passenger-count model evaluation

- Scheduled-service intensity classification
- Relative recorded passenger-volume screening by route and hour

- Route clustering and route screening

- Hypothetical additional-departure simulation

- Route merge/split analytical review

- Methodology and interpretation notes



### Relative recorded passenger volume by route and hour

The dashboard includes a relative ticketing-volume indicator that compares recorded ticket passengers with GTFS scheduled trip starts for each route and clock hour. Comparisons are made against other eligible route-hour groups from the same agency and clock hour.

A route-hour group must have observations on at least five distinct service dates. The agency-hour reference distribution must contain at least ten eligible route-hour groups. The dashboard uses the lower-interpolation 25th and 75th percentiles (P25 and P75) to label eligible groups:

- **Relatively low:** at or below P25.
- **Middle:** between P25 and P75.
- **Relatively high:** at or above P75.

The verified dashboard results contain 6,585 eligible route-hour groups:

| Agency | Total | Relatively high | Middle | Relatively low |
|---|---:|---:|---:|---:|
| DTC | 4,515 | 1,158 | 2,212 | 1,145 |
| DIMTS | 2,070 | 539 | 999 | 532 |
| **Total** | **6,585** | **1,697** | **3,211** | **1,677** |

Date and agency filters are applied before classification. Route search is used to filter the displayed results after classification.

These are relative recorded-ticketing-volume indicators, not measured passenger loads. GTFS schedules do not confirm that trips operated, ticket timestamps are not independently verified boarding times, ticket-to-route mapping is incomplete, and vehicle capacity or occupancy is unavailable. A relatively high result does not establish overcrowding, and a relatively low result does not establish underutilization.



### Launching the dashboard



From the repository root, activate the project environment and run:



```powershell

streamlit run .\app.py

```



The dashboard reads local project data and processed outputs. Ensure the expected input files are available before launching it.



## 7. Repository structure



```text

RouteRanker-Team/

├── app.py

├── dataset/

│   └── bus/                         # Delhi DTC + DIMTS GTFS feed

├── external_data/

│   └── delhi_ticketing_oct2026/     # October 2026 ticketing source

├── processed_data/

│   ├── delhi_passenger_demand/

│   ├── eda/

│   └── bus_route_features_with_observed_passengers.csv

├── reports/

│   └── DELHI_FINAL_PROJECT_REPORT.md

├── scripts/

│   └── train_delhi_passenger_demand.py

├── docs/

├── identify_inefficient_routes.py

└── README.md

```



This is a high-level view of the main project components. Additional scripts, intermediate outputs, and documentation are present in the repository.



### Important input and output files



| File or directory | Purpose |

|---|---|

| `dataset/bus/` | Combined Delhi DTC and DIMTS GTFS data |

| `external_data/delhi_ticketing_oct2026/October-Delhi.csv` | October 2026 ticketing source |

| `processed_data/bus_route_features_with_observed_passengers.csv` | Route-level GTFS and observed-ticketing features |

| `processed_data/delhi_passenger_demand/` | Passenger-count model outputs and evaluation |

| `external_data/delhi_ticketing_oct2026/delhi_date_aware_route_hour_schedule_passenger_comparison_oct2026.csv` | Date-aware schedule and ticketing comparison |

| `reports/DELHI_FINAL_PROJECT_REPORT.md` | Detailed Delhi project evidence report |



Raw GTFS and ticketing files may be subject to provider terms and data-sharing restrictions. Check source-provider requirements before redistributing source data.



## 8. Reproducibility

### Environment setup

From the repository root, create and activate a Python virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run the dashboard

The Delhi dashboard uses committed processed evidence files. The original GTFS feed and raw October ticketing CSV are not required just to launch the dashboard.

```powershell
python -m streamlit run .\app.py
```

The dashboard is a decision-support interface over existing analytical outputs. It does not retrain models, modify bus schedules, or demonstrate implemented operational changes.

### Reproduce the full analysis

Rebuilding the analytical outputs from source requires the following inputs:

- Combined Delhi DTC and DIMTS GTFS feed under `dataset/bus/`.
- October 2026 ticketing source at `external_data/delhi_ticketing_oct2026/October-Delhi.csv`.

These original source files are not included in the Git repository. Obtain them separately from their respective providers and place them at the expected paths, subject to applicable access and data-sharing permissions.

Run the relevant validation and processing scripts from the repository root, following their dependencies and input requirements. Some downstream scripts depend on intermediate outputs generated by upstream steps. Review each script and the final Delhi report before running the pipeline.

### Reproducibility limitations

A clean GitHub clone contains the committed processed evidence used by the dashboard, but does not contain all original source data needed to regenerate every result. Consequently, dashboard execution and full raw-data pipeline reproduction have different prerequisites.

## 9. Limitations and interpretation



- **Scheduled versus operated service:** GTFS represents published schedules. It does not prove that scheduled trips actually operated.

- **Ticketing coverage:** Approximately 40.8% of source ticket records were uniquely mapped to GTFS route patterns. Unmatched and ambiguous records limit coverage.

- **Recorded passengers:** Ticketing passenger counts are observations from the supplied transaction source, not a complete census of boardings or vehicle occupancy.

- **No occupancy evidence:** The project does not establish overcrowding, load factors, or passenger capacity utilization.

- **Prediction scope:** Passenger-count models are evaluated on observed ticketing rows. The small number of unseen-route test observations does not support strong claims about new-route generalization.

- **Classification scope:** Low, Medium, and High classes describe GTFS-derived scheduled-service intensity, not passenger demand.

- **Simulation scope:** Additional departures are hypothetical schedule changes. No operational implementation or before-and-after impact measurement has been performed.

- **Route-pattern interpretation:** Shared stops or similar stop sequences do not by themselves prove that routes are duplicates or should be merged.

- **Data availability:** The audited feed did not contain `calendar_dates.txt` or `shapes.txt`. Analyses requiring those files or geographic route geometry are constrained accordingly.

- **No real-time evidence:** The current analysis does not establish real-time traffic, delays, vehicle locations, or observed journey times.



## 10. Project status



The current completed scope is the Delhi end-to-end analysis using the available GTFS schedule feed and October 2026 observed ticketing data.



The dashboard and final evidence report present the resulting analyses with their data-coverage and methodology limitations.



RouteRanker should be interpreted as a reproducible analytical and decision-support prototype, not as a deployed transit optimization system or a measured operational improvement.
