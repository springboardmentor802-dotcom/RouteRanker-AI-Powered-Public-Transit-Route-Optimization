# RouteRanker – Delhi Public Bus Analysis and Passenger-Demand Modelling

- **Report date:** 30 November 2026
- **Project:** RouteRanker – AI-Powered Public Transit Route Optimization
- **Scope:** Delhi DTC and DIMTS bus services
- **GTFS source:** `dataset/bus/`
- **Observed ticketing source:** October 2026 Delhi ticketing data

---

## 1. Project Scope

This report documents the Delhi-specific RouteRanker analysis using the combined Delhi bus GTFS feed and separately supplied October 2026 ticketing observations.

The `bus` GTFS feed contains services associated with:

- Delhi Transport Corporation (DTC)
- Delhi Integrated Multi-Modal Transit System Ltd. (DIMTS)

This is distinct from the separate `delhi-dtc-20feb19` GTFS dataset.

The project combines scheduled-service information with uniquely mapped observed ticketing records to investigate route-level and hourly patterns and evaluate the prediction of recorded passengers.

**Important terminology:** Passenger values in this report refer to recorded passengers from the supplied ticketing transactions. They are not a complete count of all passengers travelling on Delhi buses.

## 2. Data Sources and Validation

### 2.1 GTFS source

The Delhi GTFS feed contains the following validated inventory:

| GTFS component | Records |
|---|---:|
| Routes | 2,403 |
| Trips | 89,393 |
| Stop-time events | 3,724,320 |
| Stop-time events with usable event time | 3,724,320 |

The feed contains one service calendar entry, with service active across all weekdays and weekends for the calendar period. No `calendar_dates.txt` file was present in the inspected feed.

The schedule data represents published GTFS information. It does not independently establish whether every scheduled trip operated.

### 2.2 Ticketing source

The supplied October 2026 ticketing file contains:

| Measure | Count |
|---|---:|
| Source ticket records | 2,559,899 |
| Source recorded passengers | 2,753,606 |
| Uniquely mapped ticket records | 1,044,671 |
| Recorded passengers in uniquely mapped records | 1,123,642 |
| Uniquely mapped GTFS routes | 969 |
| DTC routes represented | 573 |
| DIMTS routes represented | 396 |

The observation period is 1 October 2026 through 31 October 2026.

The 969 uniquely mapped routes represent 40.8% of the source ticket records. This is the proportion of records successfully mapped, not a measure of complete network or passenger coverage.

### 2.3 Route-mapping validation

The route-label audit produced:

| Mapping status | Rows |
|---|---:|
| Unique | 969 |
| Unmatched | 885 |
| Ambiguous | 405 |
| Normalized-label collisions | 0 |
| **Total** | **2,259** |

Only unique route-label matches were automatically assigned to GTFS routes. Ambiguous and unmatched labels were not automatically mapped.

The mapping uses unique `route_long_name` matches. It does not establish a universal exact match to the original ticketing system's route identifier.

A total of 1,434 GTFS routes do not have a unique ticket mapping in this analysis.

## 3. Observed Ticketing Aggregation

Ticket observations were aggregated by GTFS route, calendar date and clock hour.

The validated route-date-hour aggregation contains:

- 194,790 observed route-date-hour rows
- 1,044,671 ticket records
- 1,123,642 recorded passengers
- No duplicate route-date-hour keys
- No zero-passenger rows in the observed aggregation

The source timestamps contain the `+05:30` local offset. Aggregation uses the Asia/Kolkata local time interpretation.

Missing route-date-hour observations are not treated as zero passengers. A route-hour without a ticket record is an unobserved ticketing combination, not proof of zero passenger activity.

The highest recorded hourly passenger totals in the uniquely mapped ticketing data were:

| Clock hour | Recorded passengers |
|---|---:|
| 09:00 | 154,711 |
| 08:00 | 140,418 |
| 18:00 | 103,702 |
| 19:00 | 97,616 |
| 10:00 | 87,367 |

These values describe the mapped ticketing observations only.

### 3.1 Route-hour passenger-volume indicators

The Delhi dashboard includes an additional route-hour analysis of recorded
ticketing volume. Within the selected date range and active dashboard filters,
observations are grouped by GTFS route, agency where available, and clock hour.

For each route-hour group, the dashboard calculates:

- Total recorded passengers
- Total ticket records
- Number of distinct dates with observed ticketing records

It displays the 20 highest-volume route-hour combinations, the highest-volume
observed hour for each route, and an agency-level comparison of recorded
passenger totals.

These rankings are descriptive indicators for further investigation. They
represent accumulated recorded ticketing volume over the selected observation
period, not average passengers per departure, vehicle occupancy, capacity
utilization, or confirmed overcrowding. Differences in the number of observed
dates can affect route-hour totals. The available data does not establish how
passengers were distributed across individual buses or trips.

A missing route-hour ticket record is not evidence of zero passenger activity
or proof that no bus operated. Vehicle capacity, actual operated trips, and
vehicle-level passenger loads are not available for this analysis.



### 3.2 Relative route-hour passenger-volume screening

A schedule-normalized relative passenger-volume screening feature was added to the Delhi Ticketing Analytics dashboard. It compares recorded ticket passengers with GTFS scheduled trip starts for each route and clock hour.

The screening calculation uses:

- Recorded passengers summed across eligible observations for each route-hour.
- GTFS scheduled trip starts summed over the corresponding observations.
- Recorded passengers per scheduled trip start as the comparison ratio.
- A minimum of five distinct observed dates for each route-hour group.
- Separate comparisons within each agency and clock hour, requiring at least 10 route-hour groups in the reference distribution.

Groups are classified using the lower empirical quartile method. Values at or below the 25th percentile are labelled Relatively low; values at or above the 75th percentile are labelled Relatively high; values between the thresholds are labelled Middle range.

**Combined Delhi screening results:**

| Classification | Route-hour groups |
|---|---:|
| Relatively high | 1,697 |
| Middle range | 3,211 |
| Relatively low | 1,677 |
| **Total classified** | **6,585** |

Agency-level validation produced:

| Agency | Classified groups | Relatively high | Middle range | Relatively low |
|---|---:|---:|---:|---:|
| DTC | 4,515 | 1,158 | 2,212 | 1,145 |
| DIMTS | 2,070 | 539 | 999 | 532 |

The dashboard applies date and agency filters to the comparison data. Route search filters the displayed results after classification and does not change the reference thresholds.

These categories are relative ticketing-volume screening indicators, not measured passenger loads. GTFS scheduled trip starts do not confirm operated trips, ticket timestamps are not independently verified boarding times, and ticket mapping is incomplete. Vehicle capacity and onboard occupancy are unavailable. Therefore, relatively high does not establish overcrowding, and relatively low does not establish underutilization.

Routes or route-hour groups without sufficient matched observations are excluded from this classification rather than treated as having zero passengers.


## 4. GTFS Schedule and Ticketing Comparison

A date-aware comparison was constructed using:

- GTFS route ID
- Calendar date
- Clock hour
- Observed ticket records and recorded passengers
- GTFS schedule activity features

The comparison contains 442,233 route-date-hour rows.

### 4.1 Observation availability

| Comparison status | Rows |
|---|---:|
| Schedule and ticket observed | 166,655 |
| Schedule only, no ticket record | 247,443 |
| Ticket record, no schedule event | 28,135 |
| **Total** | **442,233** |

Schedule availability:

| Schedule availability | Rows |
|---|---:|
| Available | 414,098 |
| Unavailable | 28,135 |

Ticket observation availability:

| Ticket observation availability | Rows |
|---|---:|
| Available | 194,790 |
| Unavailable | 247,443 |

The comparison preserves missing observations rather than converting them to zero passenger counts.

### 4.2 Ticket observations without matching GTFS schedule events

The comparison identified 28,135 ticket-observed route-date-hour rows without a matching GTFS schedule event.

These rows represent:

- 694 GTFS routes
- 101,556 ticket records
- 109,332 recorded passengers

A raw GTFS stop-time audit confirmed that none of these 28,135 route-hour combinations had a corresponding raw stop-time event in the supplied GTFS feed.

This is a GTFS schedule coverage limitation. It does not establish that buses did not operate during those hours.

For modelling, these observations were retained with `schedule_record_available=False`. Missing schedule features were represented separately from observed passenger counts.

### 4.3 Midnight and service-hour validation

GTFS times were interpreted using absolute service hours, including times beyond midnight. Clock-hour comparisons use the corresponding 24-hour clock value.

The reconstructed schedule comparison matched the source schedule activity exactly for all 414,098 schedule-present rows across:

- `scheduled_stop_events`
- `scheduled_stop_activity_index`
- `scheduled_trip_starts`

No midnight alignment discrepancy was identified in these validated fields.

## 5. Exploratory Schedule and Passenger Association

An exploratory route-level analysis examined the association between:

- Mean scheduled trips per active service day
- Mean recorded passengers per observed day

The analysis included 969 uniquely mapped route profiles.

| Route group | Routes | Pearson correlation | Spearman correlation |
|---|---:|---:|---:|
| All matched routes | 969 | 0.3990 | 0.3336 |
| DIMTS | 396 | 0.1548 | 0.3110 |
| DTC | 573 | 0.4732 | 0.4109 |
| At least 25 observed days | 751 | 0.4156 | 0.3839 |

The overall association is positive but does not establish causation. The relationship differs between the two agencies.

The schedule-intensity bands were descriptive boundaries derived from the existing schedule-based classification thresholds. They were not passenger-demand labels.

These results do not establish overcrowding, actual passenger load, or the causal effect of adding or removing scheduled trips.

## 6. Passenger-Demand Modelling

### 6.1 Modelling objective

A supervised regression experiment was conducted to predict recorded passengers for route-date-hour observations with ticketing records.

The target was:

`recorded_passengers`

Only rows with an observed ticketing record were used as supervised target observations. Missing ticket observations were not converted to zero.

### 6.2 Chronological split

| Partition | Rows | Date range |
|---|---:|---|
| Training | 149,726 | 1–24 October 2026 |
| Testing | 45,064 | 25–31 October 2026 |

Training routes: 961
Testing routes: 927

The test period follows the training period chronologically.

There were only 9 test observations across 8 routes not represented in the training period. This subset is too small to support a reliable unseen-route generalization claim.

### 6.3 Model features

The model experiments used:

**Categorical features**
- `gtfs_route_id`
- `agency_name`
- `hour`
- `day_of_week`

**Numeric features**
- `scheduled_stop_events`
- `scheduled_stop_activity_index`
- `scheduled_trip_starts`
- `schedule_record_available`
- `is_weekend`

The target and `ticket_records` were excluded from predictors. Date-related leakage fields were also excluded.

The preprocessing pipeline was fitted using training data. Unseen categorical values were handled through the configured unknown-category behavior.

### 6.4 Models evaluated

The experiments included:

- Route-hour historical baseline
- Weekday-weekend calendar baseline
- Random Forest regression
- XGBoost regression

The Random Forest and XGBoost experiments used a log1p target transformation.

### 6.5 Final test-set comparison

The updated calendar baseline groups historical observations by:

`(gtfs_route_id, hour, is_weekend)`

A minimum of three training observations is required for a calendar-specific estimate. If this threshold is not met, the prediction falls back to the route-hour historical baseline.

| Model | Test rows | MAE | RMSE | R-squared |
|---|---:|---:|---:|---:|
| Route-hour historical baseline | 45,064 | 2.4599 | 4.3484 | 0.7587 |
| Weekday-weekend calendar baseline | 45,064 | 2.3366 | 3.9829 | 0.7976 |
| Random Forest | 45,064 | 3.0990 | 5.3999 | 0.6279 |
| XGBoost | 45,064 | 3.3480 | 6.4774 | 0.4646 |

The weekday-weekend calendar baseline achieved the best overall test performance among the evaluated methods.

Compared with the original route-hour baseline, it reduced:

- MAE by approximately 5.0%
- RMSE by approximately 8.4%

The Random Forest and XGBoost models did not outperform the calendar baseline on this test period.

The calendar baseline is therefore the strongest tested approach for this particular October chronological holdout. This result does not establish that it will remain best on other months or future operating conditions.

### 6.6 Calendar baseline coverage

| Measure | Value |
|---|---:|
| Minimum historical observations | 3 |
| Calendar-specific predictions | 40,681 |
| Fallback predictions | 4,383 |
| Calendar-specific coverage | 90.27% |

### 6.7 Evaluation by schedule availability

| Model | Schedule subset | Rows | MAE | RMSE | R-squared |
|---|---|---:|---:|---:|---:|
| Calendar baseline | Schedule available | 38,568 | 2.4460 | 4.1000 | 0.7968 |
| Calendar baseline | Schedule unavailable | 6,496 | 1.6872 | 3.2003 | 0.7860 |
| Random Forest | Schedule available | 38,568 | 3.2658 | 5.6020 | 0.6206 |
| Random Forest | Schedule unavailable | 6,496 | 2.1092 | 3.9951 | 0.6665 |
| XGBoost | Schedule available | 38,568 | 3.5208 | 6.6759 | 0.4611 |
| XGBoost | Schedule unavailable | 6,496 | 2.3219 | 5.1433 | 0.4473 |

The schedule-unavailable subset contains observed ticketing records without corresponding GTFS schedule events. Its lower absolute error does not imply that these records are more reliable or that schedule data is unnecessary.

### 6.8 Model interpretation

The historical calendar baseline performed better than the tested machine-learning regressors.

The result indicates that route-specific historical passenger observations, separated into weekday and weekend patterns, were useful for predicting the held-out October observations.

The evaluated models systematically underpredicted recorded passenger counts, particularly the Random Forest and XGBoost models.

The unseen-route test subset contained only nine observations. No reliable conclusion about unseen-route performance is possible.

The evaluation is limited to a single chronological holdout within October 2026. It is not evidence of performance across other months, other cities, or all Delhi bus passengers.

## 7. Generated Modelling Outputs

The passenger-demand training script is:

- `scripts/train_delhi_passenger_demand.py`

Principal outputs:

- `processed_data/delhi_passenger_demand/passenger_model_metadata.json`
- `processed_data/delhi_passenger_demand/passenger_model_evaluation_metrics.csv`
- `processed_data/delhi_passenger_demand/passenger_model_test_predictions.csv`
- `processed_data/delhi_passenger_demand/saved_models/random_forest_passenger_model.joblib`
- `processed_data/delhi_passenger_demand/saved_models/xgboost_passenger_model.joblib`

The test prediction file contains 45,064 rows and includes actual recorded passengers, schedule availability, route-hour baseline predictions, calendar baseline predictions, and machine-learning predictions.

## 8. Delhi Route Analysis and Optimization Screening

### 8.1 Route clustering

Delhi route clustering was evaluated using KMeans configurations with and without trip-duration features.

The primary baseline configuration used five features:

- Total scheduled trips
- Mean scheduled trip duration
- Distinct stops served
- Mean scheduled departure hour
- Mean straight-line trip distance

The configuration label in the original output is `baseline_6`, but the actual evaluated feature set contains five features. The label should not be interpreted as the feature count.

The selected baseline KMeans configuration used five clusters:

| Cluster | Routes |
|---|---:|
| 0 | 45 |
| 1 | 217 |
| 2 | 826 |
| 3 | 272 |
| 4 | 1,043 |
| **Total** | **2,403** |

The baseline KMeans configuration achieved a silhouette score of approximately 0.3101. The selected no-duration configuration used six clusters and achieved approximately 0.3123.

The difference is small. The five-cluster baseline was retained as the primary configuration for interpretability.

These clusters represent similarities in scheduled route characteristics. They do not represent passenger-demand classes or verified operational performance groups.

### 8.2 Passenger-ticketing overlay on clusters

The clustering results were compared with uniquely mapped recorded passenger observations.

| Cluster | Routes | Routes with ticket observations | Median recorded passengers per observed route-day |
|---|---:|---:|---:|
| 0 | 45 | 13 | 13.84 |
| 1 | 217 | 101 | 2.79 |
| 2 | 826 | 368 | 6.46 |
| 3 | 272 | 97 | 97.16 |
| 4 | 1,043 | 390 | 16.54 |

The overlay is descriptive. The clusters have different ticket-observation coverage and exposure. These values must not be interpreted as comparable passenger loads, occupancy, or complete route ridership.

### 8.3 DBSCAN comparison

DBSCAN was evaluated as a secondary clustering and outlier-screening method.

At the evaluated configuration (`eps=2`, `min_samples=5`), the result contained:

- 2 clusters
- 2,384 routes in the dominant cluster
- 5 routes in the smaller cluster
- 14 noise routes

The dominant cluster represented approximately 99.2% of the routes. Although the silhouette score was approximately 0.76, the result provided limited segmentation because nearly all routes belonged to one cluster.

DBSCAN was therefore retained as a secondary outlier-screening result, not as the primary route classification. Noise points are not automatically inefficient routes.

### 8.4 Schedule-based route review candidates

The Delhi route screening file is:

`processed_data/optimization/inefficient_route_screening_all_active_routes.csv`

Filtering to `dataset == "bus"` produced 200 review candidates from 2,403 routes.

The screening flags were based on schedule-derived characteristics:

- Low scheduled-service frequency
- Long scheduled trip duration
- Long straight-line trip distance

The thresholds included:

| Feature | Screening threshold |
|---|---:|
| Mean scheduled trips per active service day | 10 trips or fewer at the lower-quartile boundary |
| Mean scheduled trip duration | 114.904 minutes at the upper quartile |
| Mean straight-line trip distance | 28.756 km at the upper quartile |

All 200 candidates had the low-frequency flag. Of these, 199 also had long-duration and long-distance flags, while one had only the long-distance flag among those two measures.

Trip duration and distance are not independent indicators in this feed. The distance and duration values are mathematically related through the way the trip features were constructed. The screening should therefore be interpreted primarily as a low scheduled-service-frequency review with a related duration/distance proxy, rather than three independent indicators of inefficiency.

The 200 candidates were distributed as follows:

| Ticketing coverage | Routes |
|---|---:|
| Routes with observed ticket records | 68 |
| Routes without observed ticket records | 132 |
| **Total** | **200** |

Among the 68 ticket-observed candidate routes, 57 had observations on at least 20 dates and 11 had observations on 1–19 dates.

Absence of ticket records does not mean zero passenger demand. The candidates are routes requiring further review, not confirmed inefficient routes.

### 8.5 Scheduled headway analysis

A Delhi-specific full-day headway analysis reconstructed departure times from the first stop-time event of each GTFS trip.

The analysis covered:

- 89,393 GTFS trips
- 2,403 route-pattern groups
- 200 schedule-based review candidates

The 200 candidates contained:

| Measure | Routes |
|---|---:|
| Routes with at least two distinct departures and calculable headways | 169 |
| Routes with only one distinct departure | 31 |
| Total candidates | 200 |

For the 169 candidates with calculable headways:

- Median route-level median headway: 82.5 minutes
- Median route-level 90th-percentile headway: 220 minutes
- Median route-level maximum gap: 280 minutes

For comparison, non-candidate routes with calculable headways had a median route-level median headway of 22 minutes.

These are gaps between scheduled departures, not observed bus waiting times or actual operated-service headways.

The supplied feed has one service calendar entry and no `calendar_dates.txt`. Calendar-derived active service days therefore represent the available GTFS calendar assumptions, not independently verified operating days.

### 8.6 Illustrative one-additional-departure scenario

An illustrative schedule scenario was generated for the 169 candidate routes with at least two distinct scheduled departures.

For each route, the scenario inserted one synthetic departure at the midpoint of its largest scheduled departure gap.

| Measure | Result |
|---|---:|
| Candidate routes | 200 |
| Routes included in simulation | 169 |
| Single-departure routes excluded | 31 |
| Illustrative additional scheduled departures | 169 |
| Median baseline maximum gap | 280 minutes |
| Median simulated maximum gap | 175 minutes |
| Routes with lower maximum scheduled gap | 155 |
| Routes with no reduction in maximum scheduled gap | 14 |

The scenario output is:

`processed_data/optimization/delhi_frequency_simulation_one_extra_trip.csv`

A follow-up departure-time audit reconstructed the proposed midpoint for all 169 routes. The proposed times ranged from approximately 02:00 to 22:00, with most concentrated between 10:00 and 15:00.

Some large gaps span much of the day. For example, route 5803 has a largest scheduled gap of 1,220 minutes, while routes 5455 and 5456 each have a 1,215-minute gap.

These gaps may include periods outside useful operating hours. Halving such a gap mathematically does not establish that an additional departure is operationally justified.

The simulation does not account for fleet availability, driver schedules, vehicle turnaround, route running time, depot constraints, actual operated trips, or validated passenger demand at the proposed departure time.

The result is therefore an illustrative timetable-gap scenario only. It is not a deployable timetable, a confirmed frequency recommendation, or a measured passenger-service improvement.

The 31 single-departure routes could not be evaluated using this headway simulation because one departure does not provide an inter-departure gap.

### 8.7 Merge validation

Delhi-specific merge validation was obtained by filtering the route-pair schedule-validation output to `dataset == "bus"`.

A total of 68 route pairs were validated.

| Classification | Pairs |
|---|---:|
| Same stop pattern, different schedules | 34 |
| Partial complete-schedule overlap | 34 |
| **Total** | **68** |

No pair was confirmed as an exact duplicate service.

Seven validated pairs involved at least one of the 200 schedule-based review candidates. Four pairs involved two candidate routes:

- 1646 / 962 — 701UP / 701DOWN
- 2016 / 651 — 942UP / 942DOWN
- 1314 / 893 — 728EUP / 728EDOWN
- 172 / 202 — 858DOWN / 858UP

These pairs were not treated as automatic merge opportunities. Shared stop patterns and partial schedule overlap do not establish that routes are interchangeable. Direction, terminal points, service coverage, and schedule differences must be preserved.

No automatic route merges are recommended from the available validation.

### 8.8 Split validation

Delhi-specific route-pattern screening covered all 2,403 routes.

| Measure | Result |
|---|---:|
| Routes screened | 2,403 |
| Routes with one unique ordered stop pattern | 2,403 |
| Routes with multiple unique stop patterns | 0 |
| Routes with multiple endpoint pairs | 0 |
| Structurally supported split candidates | 0 |

Under this structural screening method, no Delhi route demonstrated multiple distinct stop patterns or endpoint pairs that would support a route split.

This does not establish that no future operational redesign could be useful. It means the available GTFS trip patterns do not provide structural evidence for splitting a route.

### 8.9 Route review and optimization interpretation

The combined analysis identifies schedule-based review cases, but it does not justify automatic route changes.

The 200 candidates can be prioritized for timetable and operational validation. Routes with more complete ticket-observation coverage can be examined alongside their recorded ticketing activity, while routes without observations must remain classified as having insufficient ticket evidence.

The ticket source timestamp has not been established as the actual time of passenger boarding or ticket issuance. Consequently, ticket creation-hour distributions should not be used as direct evidence of passenger boarding time or as a basis for assigning new departure times.

No route merge, route split, or frequency adjustment has been implemented.

### 8.10 Scheduled-service intensity classification

A separate classification experiment assigned Delhi routes to Low, Medium, and High scheduled-service intensity classes. This task is distinct from passenger-demand regression.

The target was `mean_scheduled_trips_per_active_service_day`, a GTFS-derived measure of scheduled-service intensity. The class boundaries were calculated from the training data:

| Boundary | Scheduled trips per active service day |
|---|---:|
| Low / Medium threshold (q33) | 14 |
| Medium / High threshold (q67) | 38 |

The classification experiment used a deterministic route-level 80:20 training and validation split, with 1,922 training routes and 481 validation routes. Preprocessing statistics and transformations were fitted using training data only.

The six input features were:

- Mean trip duration
- Median trip duration
- Distinct stops served
- Mean departure hour
- Mean straight-line trip distance
- Median straight-line trip distance

The model comparison was:

| Model | Accuracy | Balanced accuracy | Macro F1 |
|---|---:|---:|---:|
| Native XGBoost | 53.01% | 52.52% | 52.28% |
| Random Forest | 49.06% | 48.73% | 48.80% |

XGBoost performed better than Random Forest on the reported validation metrics, but the results indicate moderate classification performance. The classes should therefore be treated as schedule-based screening labels rather than definitive operational categories.

A saved XGBoost model and route prediction output were produced for inference testing. This is a held-out route inference demonstration using the project dataset, not an independent external evaluation or proof of generalization to other cities or future schedules.

These labels do not represent passenger demand, passenger load, occupancy, or overcrowding. The classification output must not be interpreted as a recommendation to increase or decrease service frequency.
## 9. Limitations

The following limitations remain important:

1. **Incomplete ticket mapping:** Only 40.8% of source ticket records were uniquely mapped to GTFS routes.
2. **Incomplete passenger coverage:** The ticketing file is not a complete Delhi bus ridership census.
3. **Route mapping:** Unique route-label matches do not establish a universal exact source-ID match.
4. **Timestamp semantics:** The exact operational meaning of `created_at` as ticket issuance time versus upload or synchronization time has not been independently established.
5. **GTFS schedule gaps:** Some ticket-observed route-hour combinations have no corresponding event in the supplied GTFS feed. This does not prove that no bus operated.
6. **Schedule versus operation:** GTFS describes scheduled service, not verified operated trips.
7. **Service calendar:** The inspected feed has no `calendar_dates.txt`; calendar-based service-day assumptions cannot validate actual operation.
8. **Model period:** Passenger-model evaluation covers one week of October 2026 as a chronological holdout.
9. **Unseen routes:** Only nine test observations belong to routes unseen during training.
10. **Passenger interpretation:** Recorded ticketing passengers must not be interpreted as occupancy, capacity utilization, or overcrowding.
11. **Clustering interpretation:** KMeans and DBSCAN use schedule-derived route characteristics. Clusters do not establish passenger-demand groups or operational performance.
12. **Route screening:** The 200 review candidates are schedule-based candidates, not confirmed inefficient routes.
13. **Distance and duration dependence:** The route distance and duration screening features are mathematically related and should not be presented as independent evidence.
14. **Headway interpretation:** Reconstructed headways represent gaps between scheduled departures, not observed waiting times or verified operated headways.
15. **Frequency simulation:** The additional-departure scenario is mathematical and does not model fleet, driver, turnaround, operating-hour, or actual-demand constraints.
16. **Merge and split evidence:** The merge validation did not confirm exact duplicate services. The split screen found no multiple-pattern candidates, but neither result proves that future route redesign is unnecessary.
17. **Operational validation:** No route changes have been implemented or measured through an operational before-and-after study.

## 10. Current Project Status

### Completed and validated

- Delhi combined DTC/DIMTS GTFS inventory
- October ticketing data inspection
- Unique ticket-route mapping audit
- Route-date-hour observed ticket aggregation
- Date-aware GTFS and ticketing comparison
- Schedule availability and raw stop-time validation
- Midnight and service-hour alignment validation
- Exploratory schedule-intensity and observed-ticketing association analysis
- Chronological passenger regression experiments
- Route-hour and weekday-weekend historical baseline comparison
- Random Forest and XGBoost passenger regression evaluation
- Low/Medium/High scheduled-service intensity classification using XGBoost and Random Forest
- Classification validation, saved XGBoost model, and held-out route inference testing
- Updated passenger model training script and saved model outputs
- Delhi KMeans configuration evaluation and clustering comparison
- DBSCAN secondary clustering evaluation
- Passenger-ticketing overlay on selected route clusters
- Delhi schedule-based route review candidate screening
- Full-day scheduled headway reconstruction
- Illustrative one-additional-departure simulation, including baseline and simulated scheduled-gap comparison
- Proposed midpoint departure-time audit
- Delhi-specific merge-pair schedule validation
- Delhi-specific structural route split screening

### Not completed or not established

- Independent confirmation of ticket timestamp semantics
- Verification of actual operated trips against the GTFS schedule
- Complete passenger coverage for all Delhi routes
- Reliable unseen-route generalization assessment
- Fleet- and driver-feasible timetable design
- Operational validation of proposed departure changes
- Implementation of route merges, splits, or frequency adjustments
- Measured baseline-versus-optimized operational outcomes

## 11. Conclusion

The Delhi RouteRanker analysis establishes a reproducible workflow connecting uniquely mapped October 2026 ticketing observations with the combined DTC/DIMTS GTFS schedule.

The weekday-weekend calendar historical baseline achieved the best evaluated passenger prediction performance, with an MAE of 2.3366 and RMSE of 3.9829 on the 45,064-row chronological test set. The tested Random Forest and XGBoost regressors did not outperform this baseline.

The route analysis evaluated KMeans and DBSCAN clustering, screened 200 schedule-based route review candidates, reconstructed scheduled departure headways, and tested an illustrative one-additional-departure scenario. The simulation reduced the median maximum scheduled gap from 280 to 175 minutes among 169 eligible routes; 155 routes had a lower simulated maximum gap and 14 had no reduction. The separate scheduled-service intensity classification achieved 53.01% accuracy with XGBoost and 49.06% with Random Forest, indicating moderate classification performance. The merge validation covered 68 Delhi route pairs and confirmed no exact duplicate service. Structural split screening found no routes with multiple unique stop patterns or endpoint pairs.

These findings provide a Delhi-specific analytical foundation for further timetable and operational review. They do not establish that the 200 candidates are inefficient, that additional departures would improve actual service, or that route changes would increase passenger outcomes.

The project has completed its Delhi-specific data integration, passenger modelling, schedule-intensity classification, route clustering, schedule-based screening, and structural merge/split analysis. Analytical simulation is complete, but operational optimization, implementation, and measured optimized outcomes remain uncompleted and must not be claimed as achieved.
