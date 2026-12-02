# RouteRanker - Milestone 3 Delhi Evidence Report

- **Report date:** 1 December 2026
- **Project:** RouteRanker - AI-Powered Public Transit Route Optimization
- **Current scope:** Delhi DTC and DIMTS bus services
- **GTFS source:** `dataset/bus/`
- **Observed ticketing source:** `external_data/delhi_ticketing_oct2026/October-Delhi.csv`
- **Evidence period:** October 2026 for observed ticketing

## 1. Executive summary

Milestone 3 has produced a Delhi-focused analytical evidence base combining GTFS schedule analysis with mapped October 2026 ticketing observations.

The work includes route-level schedule analysis, passenger-ticketing aggregation, schedule-versus-ticketing comparison, passenger-demand model evaluation, scheduled-service intensity classification, route screening, headway analysis, an illustrative frequency scenario, and route merge/split validation.

The results support further investigation and operational planning. They do not establish that scheduled trips were operated, that ticket records represent every passenger, or that proposed timetable changes would improve real-world service. No operational route changes have been implemented and no before-and-after operational outcomes have been measured.

### Main results

- Delhi GTFS contains **2,403 routes**, **89,393 trips**, and **3,724,320 stop-time events**.
- October ticketing contains **2,559,899 source records** and **2,753,606 recorded passengers**.
- Unique route mapping identified **1,044,671 records**, representing **1,123,642 recorded passengers**, across **969 GTFS routes**.
- Date-aware schedule comparison contains **442,233 route-date-hour rows**.
- The weekday/weekend calendar passenger baseline achieved the best held-out regression result: **MAE 2.3366** and **RMSE 3.9829**.
- Scheduled-service intensity classification achieved **53.01% XGBoost accuracy**.
- Schedule-based screening identified **200 routes for review**; 169 had enough distinct scheduled departures for the illustrative additional-departure scenario.
- The scenario reduced the median maximum scheduled gap from **280 to 175 minutes** for the eligible candidate groups. This is a mathematical simulation, not a measured service improvement.
- Validation examined **68 Delhi route pairs** for possible merging and found no exact duplicate pairs. Structural split screening identified no candidate routes.

## 2. Data sources and validation

### 2.1 Delhi GTFS

The current analysis uses the combined Delhi bus feed in `dataset/bus/`, covering DTC and DIMTS.

| Measure | Validated count |
|---|---:|
| Routes | 2,403 |
| Trips | 89,393 |
| Stop-time events | 3,724,320 |

The feed has one service-calendar entry active across weekdays and weekends. No `calendar_dates.txt` or `shapes.txt` was available in the audited feed.

The GTFS feed describes scheduled service. It does not independently confirm that a trip was dispatched, operated, completed, or followed its scheduled timetable.

### 2.2 October 2026 ticketing data

The observed ticketing source is `external_data/delhi_ticketing_oct2026/October-Delhi.csv`, covering 1-31 October 2026.

| Measure | Count |
|---|---:|
| Raw ticket records | 2,559,899 |
| Raw recorded passengers | 2,753,606 |
| Uniquely mapped ticket records | 1,044,671 |
| Passengers in uniquely mapped records | 1,123,642 |
| Uniquely mapped GTFS routes | 969 |
| DTC routes mapped | 573 |
| DIMTS routes mapped | 396 |

The mapping audit identified 885 unmatched and 405 ambiguous route-label rows, with zero normalized-label collisions. The uniquely mapped records represent approximately **40.8% of the raw source records**.

This percentage is a record-mapping proportion, not a measurement of total network coverage or total passenger coverage. The remaining GTFS routes without unique ticket mapping must not be interpreted as having zero passenger demand.

### 2.3 Ticketing aggregation

Ticket records were aggregated by GTFS route, local service date, and hour using the source timestamp's `+05:30` local-time offset.

The route-date-hour aggregation contains:

- 194,790 rows
- 1,044,671 ticket records
- 1,123,642 recorded passengers
- No duplicate route-date-hour keys
- No zero-passenger aggregation rows

A missing route-date-hour ticket observation is not equivalent to zero passenger demand. Ticketing records also do not establish vehicle occupancy, passenger load, or overcrowding.

## 3. GTFS schedule and ticketing comparison

The date-aware comparison contains **442,233 route-date-hour rows**.

| Schedule/ticket status | Rows |
|---|---:|
| Schedule and ticketing both present | 166,655 |
| Schedule present, ticketing absent | 247,443 |
| Ticketing present, schedule absent | 28,135 |
| **Total** | **442,233** |

Schedule activity was available in 414,098 rows and unavailable in 28,135 rows. Ticketing was available in 194,790 rows.

The ticket-only rows cover 694 routes and contain 101,556 ticket records representing 109,332 recorded passengers. Raw stop-time validation found no matching scheduled stop-time event in those route-hour rows. This establishes a schedule-data mismatch, not proof that no bus operated.

A midnight-alignment validation matched schedule activity across all 414,098 schedule-present rows.

### 3.1 Hourly observed passenger pattern

The highest mapped hourly recorded passenger totals were:

| Hour | Recorded passengers |
|---|---:|
| 09:00 hour | 154,711 |
| 08:00 hour | 140,418 |
| 18:00 hour | 103,702 |
| 19:00 hour | 97,616 |
| 10:00 hour | 87,367 |

These are totals from uniquely mapped ticket records, not complete network passenger counts.


### 3.2 Relative route-hour passenger-volume screening

The Delhi dashboard was extended with a schedule-normalized relative passenger-volume screening analysis using matched October 2026 ticketing observations and GTFS scheduled trip starts.

For each route and clock hour, recorded passengers and scheduled trip starts are aggregated across eligible observations. The ratio of recorded passengers to scheduled trip starts is compared with other routes belonging to the same agency in the same hour.

Eligibility and classification rules:

- At least five distinct observed dates per route-hour group.
- At least 10 route-hour groups in an agency-hour reference distribution.
- Lower empirical quartile interpolation for the 25th and 75th percentile thresholds.
- Relatively low: at or below P25.
- Relatively high: at or above P75.
- Middle range: between P25 and P75.

**Validated combined results:**

| Classification | Route-hour groups |
|---|---:|
| Relatively high | 1,697 |
| Middle range | 3,211 |
| Relatively low | 1,677 |
| **Total** | **6,585** |

**Agency-level results:**

| Agency | Total | Relatively high | Middle range | Relatively low |
|---|---:|---:|---:|---:|
| DTC | 4,515 | 1,158 | 2,212 | 1,145 |
| DIMTS | 2,070 | 539 | 999 | 532 |

The dashboard was tested with date, agency, and route filters. The combined and DTC screening counts matched the independently validated analytical results. Route search filters displayed rows after classification, leaving the agency-hour benchmark distribution unchanged.

These results describe relative recorded ticketing volume per scheduled trip start. They do not establish actual onboard loads, overcrowding, or underutilization. Scheduled trips are not verified operated trips; ticket timestamps are not independently verified boarding times; ticket mapping is incomplete; and vehicle capacity and occupancy data are unavailable. Insufficiently observed route-hour groups are excluded, not assigned zero passenger volume.


### 3.3 Schedule intensity and observed ticketing association

Across 969 uniquely mapped route profiles, the association between schedule activity and observed ticketing was:

| Group | Pearson correlation | Spearman correlation |
|---|---:|---:|
| All mapped routes | 0.3990 | 0.3336 |
| DTC | 0.4732 | 0.4109 |
| DIMTS | 0.1548 | 0.3110 |
| At least 25 observed days | 0.4156 | 0.3839 |

These are descriptive associations. They do not establish causation or demonstrate that scheduled supply is sufficient for passenger demand.

## 4. Route clustering

KMeans clustering was used to group Delhi routes by schedule-derived characteristics. The selected five-cluster configuration used:

- Total scheduled trips
- Mean scheduled trip duration
- Distinct stops served
- Mean scheduled departure hour
- Mean straight-line trip distance

The five cluster sizes were **45, 217, 826, 272, and 1,043 routes**, totalling 2,403 routes. The reported silhouette score was approximately **0.3101**.

A configuration without the duration feature achieved a silhouette score of approximately **0.3123** with six clusters. The small difference did not provide a strong reason to prefer the larger configuration, so the five-cluster solution was retained for interpretability.

### 4.1 Ticketing overlay

Observed ticketing was summarized across routes with available mapped ticket data. The number of routes with observed ticketing differed by cluster:

| Cluster | Routes | Routes with observed ticketing | Median recorded passengers per observed route-day |
|---|---:|---:|---:|
| 0 | 45 | 13 | 13.84 |
| 1 | 217 | 101 | 2.79 |
| 2 | 826 | 368 | 6.46 |
| 3 | 272 | 97 | 97.16 |
| 4 | 1,043 | 390 | 16.54 |

This overlay is descriptive and is affected by unequal ticketing coverage. It must not be interpreted as vehicle occupancy, passenger load, or a complete comparison of demand across every route.

### 4.2 DBSCAN comparison

The DBSCAN configuration using `eps=2` and `min_samples=5` produced two clusters: one dominant group of 2,384 routes, a small group of five routes, and 14 noise points.

Although its reported silhouette score was approximately 0.76, the dominant cluster contained about 99.2% of routes. DBSCAN was therefore treated as a secondary outlier-screening result rather than the main route segmentation.

Noise points are not automatically inefficient routes.

## 5. Scheduled-service intensity classification

This classification predicts a schedule-derived target:

`mean_scheduled_trips_per_active_service_day`

It is a scheduled-service intensity classification task, separate from passenger-demand regression.

The Delhi combined-feed dataset is labelled `bus` in the classification comparison outputs.

| Measure | Value |
|---|---:|
| Training routes | 1,922 |
| Validation routes | 481 |
| Training q33 boundary | 14 |
| Training q67 boundary | 38 |
| Features used | 6 |

The classes were derived from training-data quantiles. The model used schedule-related route characteristics, including trip duration, stop count, departure time, and straight-line distance.

### 5.1 Model comparison

| Model | Accuracy | Balanced accuracy | Macro F1 |
|---|---:|---:|---:|
| Native XGBoost | 53.01% | 52.52% | 52.28% |
| Random Forest | 49.06% | 48.73% | 48.80% |

The results indicate moderate classification performance. They do not establish passenger-demand levels, route quality, or operational efficiency.

The separate `delhi-dtc-20feb19` classification result is excluded from this current Delhi combined-feed analysis because it belongs to an older, separate DTC feed.

## 6. Passenger-demand modelling

### 6.1 Target and evaluation design

The regression target is `recorded_passengers`, using route-hour observations with mapped ticket records. The `ticket_records` count was excluded as a predictor to avoid using a direct proxy for the target.

The data was divided chronologically:

| Partition | Period | Rows |
|---|---|---:|
| Training | 1-24 October 2026 | 149,726 |
| Testing | 25-31 October 2026 | 45,064 |

There were 961 routes in training and 927 in testing. Only nine test observations across eight routes belonged to routes unseen during training. This is too small to support reliable claims about generalization to unseen routes.

### 6.2 Model comparison

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Route-hour historical baseline | 2.4599 | 4.3484 | 0.7587 |
| Weekday/weekend calendar baseline | **2.3366** | **3.9829** | **0.7976** |
| Random Forest | 3.0990 | 5.3999 | 0.6279 |
| XGBoost | 3.3480 | 6.4774 | 0.4646 |

The weekday/weekend calendar baseline performed best on the held-out week. It uses route, hour, and weekday/weekend groupings, with a minimum of three historical observations and a fallback for groups without enough history.

It generated 40,681 calendar predictions and 4,383 fallback predictions, covering 90.27% of test rows through the calendar lookup.

The machine-learning models performed worse than the calendar baseline on this test period and showed systematic underprediction. The results do not justify claiming that the more complex models outperform the simpler historical baseline.

### 6.3 Schedule availability sensitivity

For the calendar baseline:

| Test subset | Rows | MAE | RMSE | R² |
|---|---:|---:|---:|---:|
| Schedule available | 38,568 | 2.4460 | 4.1 | 0.7968 |
| Schedule unavailable | 6,496 | 1.6872 | 3.2003 | 0.7860 |

The evaluation covers one October holdout week. It is not evidence of performance across other months, seasons, service disruptions, or future operating conditions.

## 7. Schedule-based route review screening

The Delhi screening identified **200 candidate routes** among 2,403 routes for further review.

The screening used schedule-derived indicators. The principal thresholds included:

- Mean scheduled trips per active service day at or below 10
- Mean trip duration at or above approximately 114.904 minutes
- Mean straight-line trip distance at or above approximately 28.756 km

All 200 candidates were flagged as low-frequency. Most also met the long-duration and long-distance flags. Duration and straight-line distance are related measures and should not be treated as independent proof of inefficiency.

### 7.1 Ticketing coverage of candidates

Of the 200 candidate routes:

- 68 had observed mapped ticketing data.
- 132 had no observed mapped ticketing data.
- Of the 68 with observations, 57 had observations on at least 20 dates and 11 had observations on 1-19 dates.

The absence of mapped ticketing data for a candidate is not evidence of low or zero passenger demand. The screening is a shortlist for investigation, not a confirmed list of inefficient routes.

## 8. Scheduled headway analysis

The headway analysis grouped the 89,393 scheduled trips into 2,403 route-pattern groups.

Among the 200 review candidates:

- 169 had at least two distinct scheduled departures and could be included in the gap simulation.
- 31 had only one distinct scheduled departure and were excluded from that simulation.

For the 169 eligible candidate groups:

| Scheduled headway measure | Median across route groups |
|---|---:|
| Route-level median headway | 82.5 minutes |
| Route-level 90th-percentile headway | 220 minutes |
| Route-level maximum gap | 280 minutes |

The corresponding median route-level median headway among non-candidate routes was 22 minutes.

These values describe gaps between scheduled departures. They do not measure actual waiting times, dispatch regularity, or observed vehicle headways.

## 9. Illustrative additional-departure scenario

A mathematical scenario inserted one synthetic departure near the midpoint of the largest scheduled gap for each of the 169 eligible candidate groups.

| Measure | Result |
|---|---:|
| Eligible route-pattern groups | 169 |
| Synthetic additional departures | 169 |
| Median baseline maximum scheduled gap | 280 minutes |
| Median simulated maximum scheduled gap | 175 minutes |
| Groups with a lower maximum gap | 155 |
| Groups with no change | 14 |

The scenario demonstrates how an additional scheduled departure can reduce a large timetable gap under the chosen assumptions.

It does not establish that the additional departures are operationally feasible or that they would reduce actual passenger waiting time. No fleet availability, driver schedules, depot constraints, vehicle turnaround, running-time feasibility, operating costs, or observed demand response was modelled. The simulated departures were not implemented.

## 10. Route merge and split validation

### 10.1 Merge validation

A total of 68 Delhi route pairs were examined:

- 34 pairs shared the same stop pattern but had different schedules.
- 34 pairs had partial overlap in their complete stop sequences.
- No pair was confirmed as an exact duplicate.
- Seven examined pairs involved routes in the schedule-based candidate set.

Four candidate-to-candidate pairs were specifically identified for review:

| Route IDs | Route labels |
|---|---|
| 1646 / 962 | 701UP / 701DOWN |
| 2016 / 651 | 942UP / 942DOWN |
| 1314 / 893 | 728EUP / 728EDOWN |
| 172 / 202 | 858DOWN / 858UP |

Shared stops or similar stop patterns do not by themselves justify merging routes. Direction, service patterns, schedules, passenger use, and operational constraints require review before any change.

### 10.2 Split screening

All 2,403 Delhi routes were screened for structural stop-pattern variation:

- 2,403 routes had one unique ordered stop pattern.
- Zero routes had multiple ordered stop patterns in the screened evidence.
- Zero routes had multiple endpoint pairs.
- Zero structural split candidates were identified.

This result means the available GTFS evidence did not identify a structural split candidate under the applied rules. It does not prove that no route redesign or service separation could ever be useful.

## 11. Evidence inventory

The following current evidence files were verified in the project workspace.

### 11.1 Core Delhi inputs and route features

- `dataset/bus/routes.txt`
- `dataset/bus/trips.txt`
- `dataset/bus/stops.txt`
- `dataset/bus/stop_times.txt`
- `dataset/bus/calendar.txt`
- `external_data/delhi_ticketing_oct2026/October-Delhi.csv`
- `processed_data/bus_route_features_with_observed_passengers.csv`

### 11.2 Ticketing and schedule comparison

- `external_data/delhi_ticketing_oct2026/unique_ticket_to_gtfs_route_mapping.csv`
- `external_data/delhi_ticketing_oct2026/route_label_gtfs_audit.csv`
- `external_data/delhi_ticketing_oct2026/delhi_ticket_mapping_status_summary.csv`
- `external_data/delhi_ticketing_oct2026/delhi_route_hour_observed_ticket_counts.csv`
- `external_data/delhi_ticketing_oct2026/delhi_route_hour_passenger_schedule_comparison.csv`
- `external_data/delhi_ticketing_oct2026/delhi_date_aware_route_hour_schedule_passenger_comparison_oct2026.csv`
- `external_data/delhi_ticketing_oct2026/delhi_observed_hourly_passenger_summary.csv`
- `external_data/delhi_ticketing_oct2026/delhi_observed_daily_passenger_summary.csv`
- `external_data/delhi_ticketing_oct2026/delhi_observed_agency_passenger_summary.csv`

### 11.3 Passenger-demand model

- `scripts/train_delhi_passenger_demand.py`
- `processed_data/delhi_passenger_demand/passenger_model_metadata.json`
- `processed_data/delhi_passenger_demand/passenger_model_evaluation_metrics.csv`
- `processed_data/delhi_passenger_demand/passenger_model_test_predictions.csv`
- `processed_data/delhi_passenger_demand/saved_models/random_forest_passenger_model.joblib`
- `processed_data/delhi_passenger_demand/saved_models/xgboost_passenger_model.joblib`

### 11.4 Classification evaluation

The classification comparison files contain multiple datasets. The Delhi combined-feed result is the row labelled `bus`.

- `processed_data/classification_evaluation/xgboost_random_forest_comparison.csv`
- `processed_data/classification_evaluation/xgboost_classification_comparison.csv`
- `processed_data/classification_evaluation/xgboost_classification_reports.txt`
- `processed_data/classification_evaluation/xgboost_random_forest_reports.txt`

Only the `bus` rows are relevant to the current Delhi combined-feed classification result. Results for other cities and the older `delhi-dtc-20feb19` feed are outside this report's scope.

### 11.5 Route screening and headway scenario

- `processed_data/optimization/delhi_inefficient_route_screening.csv`
- `processed_data/optimization/delhi_full_day_headway_route_summary.csv`
- `processed_data/optimization/delhi_frequency_simulation_one_extra_trip.csv`

The clustering, merge, and split results are summarized in this report and the Delhi final project report. Their individual output locations should be verified before adding further file paths to this inventory.

## 12. Limitations and outstanding work

The following limitations remain material:

1. **Incomplete ticket mapping:** Only 40.8% of source ticket records were uniquely mapped to GTFS routes. Unmatched and ambiguous records remain outside the route-level analysis.
2. **Incomplete passenger coverage:** Ticket records may not represent every passenger or every service. Missing ticket observations must not be treated as zero demand.
3. **Timestamp semantics:** The operational meaning of `created_at` (for example, issue, upload, or synchronization time) requires confirmation.
4. **Schedule versus operation:** GTFS describes planned service and does not verify actual dispatch or completion.
5. **Calendar limitations:** The audited feed has no `calendar_dates.txt`, limiting exception-date interpretation.
6. **Model generalization:** Passenger regression was evaluated on one held-out October week. Only nine test observations came from unseen routes.
7. **Classification performance:** Scheduled-service intensity classification achieved moderate performance and predicts a schedule-derived target, not passenger demand.
8. **No occupancy evidence:** The available analysis does not measure vehicle occupancy, passenger load, or overcrowding.
9. **Screening uncertainty:** The 200 candidate routes require further operational and passenger-evidence review.
10. **Scenario feasibility:** The additional-departure simulation does not model fleet, driver, depot, or full timetable constraints.
11. **No implemented optimization:** No route, timetable, or frequency change has been implemented and no before-and-after outcome has been measured.

### Remaining work

- Confirm the meaning and timing of the ticketing `created_at` field with the data provider.
- Improve route mapping and investigate unmatched and ambiguous ticket records.
- Obtain reliable operated-trip or vehicle-tracking evidence to compare actual operations with GTFS schedules.
- Seek broader passenger observations and additional time periods for model validation.
- Evaluate passenger-demand predictions on further chronological holdouts and a substantially larger unseen-route sample.
- Validate candidate route changes against fleet, driver, depot, running-time, and service constraints.
- Conduct operational review before proposing or implementing any route merge, split, or frequency change.
- Measure outcomes after any approved operational change before claiming an improvement.

## 13. Final Milestone 3 status

Milestone 3 has delivered a Delhi-only analytical foundation with linked GTFS schedule and observed ticketing evidence, route-level analysis, classification and regression evaluation, schedule-based route screening, headway analysis, an illustrative timetable scenario, and merge/split screening.

The strongest passenger regression result in the current held-out evaluation is the weekday/weekend calendar baseline, with MAE 2.3366 and RMSE 3.9829. The scheduled-service intensity classifier achieved 53.01% XGBoost accuracy. The route screening identified 200 candidates, of which 169 were eligible for the illustrative additional-departure scenario.

These results are evidence for further investigation, not proof of operational inefficiency or improved service. Actual operated-trip validation, broader passenger coverage, operational feasibility assessment, implementation, and measured before-and-after evaluation remain outstanding.

**Conclusion:** The Delhi analysis and evidence pipeline are substantially completed. Operational route optimization has not yet been completed or validated in service.
