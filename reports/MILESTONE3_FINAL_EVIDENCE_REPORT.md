# RouteRanker - Milestone 3 Evidence Report

Report generated: 2026-11-11

Scope: analytical evaluation and optimization screening across available GTFS datasets.

## 1. Clustering evaluation

### KMeans evaluation results

```text
                                        dataset  routes               configuration  best_k  best_silhouette                                                                                                                                 features_used  status  error
                          Ahmedabad_gtfs_compat     633         baseline_6_features       5         0.343452 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                          Ahmedabad_gtfs_compat     633 without_duration_5_features       5         0.376593                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                                  bangalore_mtc    4416         baseline_6_features       6         0.379539 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                                  bangalore_mtc    4416 without_duration_5_features       4         0.412667                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                                            bus    2403         baseline_6_features       5         0.310065                      total_trips, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                                            bus    2403 without_duration_5_features       6         0.312259                                                  total_trips, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                           chennai-unified-gtfs    4725         baseline_6_features       6         0.337380 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                           chennai-unified-gtfs    4725 without_duration_5_features       2         0.418193                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                              delhi-dtc-20feb19     543         baseline_6_features       7         0.563694                      total_trips, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                              delhi-dtc-20feb19     543 without_duration_5_features       8         0.589762                                                  total_trips, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                                 KochiTransport     473         baseline_6_features       2         0.764354                      total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_trip_straight_line_distance_km SUCCESS    NaN
                                 KochiTransport     473 without_duration_5_features       2         0.804937                                                  total_trips, distinct_directions, distinct_stops_served, mean_trip_straight_line_distance_km SUCCESS    NaN
                             mumbai_gtfs_compat     612         baseline_6_features       7         0.435361 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                             mumbai_gtfs_compat     612 without_duration_5_features       6         0.451321                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                     pune_mdb-3137-202610080025     315         baseline_6_features       3         0.378587 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                     pune_mdb-3137-202610080025     315 without_duration_5_features       5         0.366303                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                             Rajkot_gtfs_compat     150         baseline_6_features       6         0.357979 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
                             Rajkot_gtfs_compat     150 without_duration_5_features       6         0.395876                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
telangana_opendata_gtfs_tgsrtc_08_february_2026    1031         baseline_6_features       4         0.386382 total_trips, distinct_directions, mean_trip_duration_minutes, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
telangana_opendata_gtfs_tgsrtc_08_february_2026    1031 without_duration_5_features       5         0.496701                             total_trips, distinct_directions, distinct_stops_served, mean_departure_hour, mean_trip_straight_line_distance_km SUCCESS    NaN
```

### KMeans and DBSCAN comparison

```text
                   dataset algorithm feature_configuration  route_count  cluster_count  silhouette_score  davies_bouldin_score  calinski_harabasz_score  selected_parameter parameter_name
     Ahmedabad_gtfs_compat    DBSCAN          six_features          575              2          0.277087              1.505104               212.629342                1.00            eps
     Ahmedabad_gtfs_compat    KMeans   baseline_6_features          575              5          0.344607              1.002908               252.111146                5.00              k
             bangalore_mtc    DBSCAN          six_features         4303              2          0.278010              1.610103              1126.138105                0.75            eps
             bangalore_mtc    KMeans   baseline_6_features         4303              5          0.370128              1.002467              1809.545458                6.00              k
                       bus    DBSCAN          six_features         2389              2          0.763353              0.254976               139.100112                2.00            eps
                       bus    KMeans   baseline_6_features         2389              5          0.311954              0.995187               843.469146                5.00              k
      chennai-unified-gtfs    DBSCAN          six_features         4715              2          0.394567              1.146106              1618.236860                2.00            eps
      chennai-unified-gtfs    KMeans   baseline_6_features         4715              6          0.339861              0.964025              2120.482186                6.00              k
         delhi-dtc-20feb19    DBSCAN          six_features          524              3          0.637131              0.559977                95.796234                2.00            eps
         delhi-dtc-20feb19    KMeans   baseline_6_features          524              6          0.582889              1.020717               235.897788                7.00              k
            KochiTransport    DBSCAN          six_features          459              3          0.796439              0.161098               157.493351                0.50            eps
            KochiTransport    KMeans   baseline_6_features          459              2          0.799256              0.242537               310.997713                2.00              k
        mumbai_gtfs_compat    DBSCAN          six_features          601              2          0.379051              1.312873               167.488786                1.50            eps
        mumbai_gtfs_compat    KMeans   baseline_6_features          601              6          0.429848              0.785347               366.543409                7.00              k
pune_mdb-3137-202610080025    DBSCAN          six_features          294              2          0.515735              0.461748                52.725754                1.00            eps
pune_mdb-3137-202610080025    KMeans   baseline_6_features          294              2          0.383551              0.971018               190.097822                3.00              k
        Rajkot_gtfs_compat    DBSCAN          six_features          135              2          0.346657              0.990238                49.455864                1.50            eps
        Rajkot_gtfs_compat    KMeans   baseline_6_features          135              5          0.355623              1.027716                58.342094                6.00              k
                 telangana    DBSCAN          six_features         1001              2          0.298830              1.363571               275.269171                1.25            eps
                 telangana    KMeans   baseline_6_features         1001              3          0.304094              1.095518               209.488426                4.00              k
```

The comparison uses common route subsets per dataset. DBSCAN noise points are excluded from its silhouette calculation. Silhouette score alone does not establish operational usefulness.

## 2. Classification evaluation

### Classification model metrics

```text
                                        dataset          model  training_routes  validation_routes  accuracy  balanced_accuracy  macro_f1
                          Ahmedabad_gtfs_compat Native XGBoost              505                128  0.593750           0.588319  0.594700
                          Ahmedabad_gtfs_compat  Random Forest              505                128  0.617188           0.611396  0.614825
                                  bangalore_mtc Native XGBoost             3535                881  0.749149           0.708448  0.710741
                                  bangalore_mtc  Random Forest             3535                881  0.671964           0.654954  0.650721
                                            bus Native XGBoost             1922                481  0.530146           0.525153  0.522764
                                            bus  Random Forest             1922                481  0.490644           0.487283  0.487986
                           chennai-unified-gtfs Native XGBoost             3773                952  0.720588           0.718737  0.720102
                           chennai-unified-gtfs  Random Forest             3773                952  0.669118           0.669847  0.669178
                              delhi-dtc-20feb19 Native XGBoost              434                109  0.449541           0.436191  0.395772
                              delhi-dtc-20feb19  Random Forest              434                109  0.440367           0.428188  0.385762
                             mumbai_gtfs_compat Native XGBoost              482                130  0.484615           0.485931  0.486536
                             mumbai_gtfs_compat  Random Forest              482                130  0.515385           0.517677  0.508494
                     pune_mdb-3137-202610080025 Native XGBoost              252                 63  0.571429           0.602593  0.562102
                     pune_mdb-3137-202610080025  Random Forest              252                 63  0.603175           0.618889  0.605159
                             Rajkot_gtfs_compat Native XGBoost              120                 30  0.700000           0.722222  0.708418
                             Rajkot_gtfs_compat  Random Forest              120                 30  0.633333           0.638889  0.630994
telangana_opendata_gtfs_tgsrtc_08_february_2026 Native XGBoost              824                207  0.714976           0.690756  0.691724
telangana_opendata_gtfs_tgsrtc_08_february_2026  Random Forest              824                207  0.690821           0.675735  0.676034
```

Macro-F1 winner counts: model
Native XGBoost    6
Random Forest     3

**Target interpretation:** The classification target is based on mean scheduled trips per active service day and is divided into low, medium and high schedule-frequency classes. It is not a passenger occupancy, ridership or overcrowding label. GTFS schedule features can also be correlated with this schedule-derived target.

### Saved-model validation coverage

```text
                                        dataset                      status  validation_routes  evaluated_routes  excluded_missing_target  feature_count  q33        q67  accuracy  macro_f1
                          Ahmedabad_gtfs_compat                   EVALUATED              128.0             128.0                      0.0            7.0  6.0  17.000000  0.593750  0.594700
                                  bangalore_mtc                   EVALUATED              887.0             881.0                      6.0            7.0  2.0   6.000000  0.749149  0.710741
                                            bus                   EVALUATED              481.0             481.0                      0.0            6.0 14.0  38.000000  0.530146  0.522764
                           chennai-unified-gtfs                   EVALUATED             1081.0             952.0                    129.0           10.0  1.0   5.000000  0.720588  0.720102
                              delhi-dtc-20feb19                   EVALUATED              109.0             109.0                      0.0            6.0  9.0  30.000000  0.449541  0.395772
                                 KochiTransport INELIGIBLE - NO SAVED MODEL                NaN               NaN                      NaN            NaN  NaN        NaN       NaN       NaN
                             mumbai_gtfs_compat                   EVALUATED              187.0             130.0                     57.0            7.0 76.0 167.000000  0.484615  0.486536
                     pune_mdb-3137-202610080025                   EVALUATED               63.0              63.0                      0.0            7.0 10.0  38.000000  0.571429  0.562102
                             Rajkot_gtfs_compat                   EVALUATED               30.0              30.0                      0.0            7.0  2.0  23.000000  0.700000  0.708418
telangana_opendata_gtfs_tgsrtc_08_february_2026                   EVALUATED              207.0             207.0                      0.0            7.0  4.0  19.666667  0.714976  0.691724
```

Saved-model inference smoke-test rows: **3,173**.

Inference scope limitation: Ahmedabad's new-route prediction file contains holdout routes only. The other eight full-dataset prediction files include both training and validation routes; their training-route predictions are in-sample and must not be described as unseen-route generalization.

## 3. Optimization screening

Inefficient-route screening contains **1,802 review candidates**. These are screening flags, not confirmed inefficient services.

Frequency review contains **15,301 route records**.

Frequency categories:

frequency_review_category
Middle range - no adjustment flagged          9473
High frequency - review possible reduction    3543
Low frequency - review possible increase      2285

Recommendation statuses:

recommendation_status
Review flag only - not an operational recommendation    15301

Completed merge-validation report: **20,597 candidate pairs across 10 datasets**.

Duplicate route-pair records: **0**.

Merge validation classifications:

The consolidated validation contains two evidence groups:

**Existing validation: 19,967 pairs**

| Original classification | Pair count |
|---|---:|
| Same stop pattern - different schedules | 19,579 |
| Partial complete-schedule overlap | 333 |
| Exact duplicate service - manual review | 51 |
| Exact schedule match - direction unverified | 4 |
| **Total** | **19,967** |

**Additional Delhi/Pune validation: 630 pairs**

| Validation status | Pair count |
|---|---:|
| Shared stops only - no complete pattern match | 630 |

The original 19,967 records use the `classification` field. The additional 630 records use `validation_status`; the blank validation_status values on the older records do not mean those records were unvalidated.

Existing schedule-match counts:
- Pairs with one or more same-direction complete-schedule matches: 282
- Total same-direction complete-schedule matches: 923
- Pairs with one or more complete-schedule matches when direction is ignored: 388
- Total complete-schedule matches when direction is ignored: 1,161

The 630 additional Delhi/Pune pairs had zero exact ordered-pattern, reverse-pattern and complete-schedule matches.

Merge recommendation groups: **21**.

Automatic-merge flags:
automatic_merge
False    21

Original split screening: **4,112 candidates** across 8 datasets.

Direction-aware split review: **56 groups** across 2 datasets.

Groups with differing stop counts: 50

Groups with differing departure-period profiles: 27

**Optimization interpretation:** Merge, split and frequency outputs are review candidates or screening flags. They do not establish that a route should be merged, split or have its frequency changed.

### Current versus proposed status

```text
                                        dataset  operational_changes_applied  optimized_outcome_measured                                                            comparison_status
                          Ahmedabad_gtfs_compat                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                                  bangalore_mtc                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                                            bus                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                           chennai-unified-gtfs                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                              delhi-dtc-20feb19                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                                 KochiTransport                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                             mumbai_gtfs_compat                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                     pune_mdb-3137-202610080025                        False                       False Current baseline vs proposed review candidates; optimization not implemented
                             Rajkot_gtfs_compat                        False                       False Current baseline vs proposed review candidates; optimization not implemented
telangana_opendata_gtfs_tgsrtc_08_february_2026                        False                       False Current baseline vs proposed review candidates; optimization not implemented
```

operational_changes_applied counts:
operational_changes_applied
False    10

optimized_outcome_measured counts:
optimized_outcome_measured
False    10

## 4. Data-quality and validation limitations

### Travel-time validation summary

```text
                                        dataset  trips  stop_time_rows  invalid_sequences  invalid_arrivals  invalid_departures  trips_with_time_order_issues  missing_durations  negative_durations  trips_over_12h  trips_over_48h  trips_with_gaps_over_60m  segments_over_60m  segments_over_120m  segments_over_360m  trips_with_repeated_blocks  max_repeated_block_length
                          Ahmedabad gtfs_compat  14323          646471                  0                 0                   0                             0                  0                   0              77              35                        76                 90                  90                  90                           0                          0
                                  bangalore mtc  57836         1540686                  0                 0                   0                             0                  0                   0               1               0                       249                261                  16                   0                           0                          0
                                            bus  89393         3724320                  0                 0                   0                             0                  0                   0               5               0                      1342               3052                 310                   0                           0                          0
                           chennai-unified-gtfs  48435         1389081                  0                 0                   0                             0                  0                   0               0               0                        93                 94                   0                   0                           0                          0
                              delhi-dtc-20feb19  16562          389145                  0                 0                   0                             0                  0                   0               0               0                         0                  0                   0                   0                           0                          0
                                 KochiTransport    933           46648                  0                 0                   0                             0                  0                   0               0               0                         0                  0                   0                   0                           0                          0
                             mumbai gtfs_compat  99080         2655026                  0                 0                   0                             0                  0                   0               0               0                       109                224                  78                   0                           0                          0
                     pune mdb-3137-202610080025  10128          429302                  0                 0                   0                             0                  0                   0               0               0                        47                 47                  47                   0                           0                          0
                             Rajkot gtfs_compat   3168           94206                  0                 0                   0                             0                  0                   0               0               0                         0                  0                   0                   0                           0                          0
telangana_opendata_gtfs_tgsrtc_08_february_2026  44892         1132807                  0                 0                   0                             0                  0                   0           23937             829                     20039             196511                6319                  52                           2                         16
```

Travel-time anomalies and long scheduled gaps require interpretation. GTFS times can exceed 24:00, and scheduled trip duration is not actual observed travel time. Suspicious segments are review flags, not automatically invalid records.

## 5. Frequency-adjustment scenario simulation

A mathematical stress test was performed on the 2,609 qualifying frequency-pattern groups across nine datasets. KochiTransport had no qualifying groups.

Two hypothetical scenarios were tested:
- 10% fewer unique departure slots.
- 20% fewer unique departure slots.

Departure slots were thinned across each pattern-period group while preserving the accounting of simultaneous trip records. Headways were recalculated using the retained departure slots.

### Aggregate results

| Metric | 10% fewer slots | 20% fewer slots |
|---|---:|---:|
| Candidate groups tested | 2,609 | 2,609 |
| Groups passing all exploratory limits | 2,053 | 1,383 |
| Pass rate | 78.7% | 53.0% |
| Unique departure slots removed | 10,057 | 21,312 |
| Estimated trip records affected | 10,260 | 21,693 |
| Worst scenario maximum headway | 50 min | 55 min |

Exploratory limits: at least 20 retained unique departures, P90 headway no greater than 15 minutes, and maximum within-period headway no greater than 30 minutes.

### Dataset-level results

| Dataset | Candidate groups | 10% groups passing | 20% groups passing |
|---|---:|---:|---:|
| Ahmedabad | 73 | 46 | 9 |
| Bangalore MTC | 289 | 212 | 137 |
| bus | 618 | 505 | 351 |
| Chennai | 234 | 143 | 84 |
| Delhi DTC | 81 | 51 | 22 |
| KochiTransport | 0 | Not applicable | Not applicable |
| Mumbai | 1,135 | 970 | 700 |
| Pune | 36 | 13 | 1 |
| Rajkot | 9 | 8 | 7 |
| Telangana | 134 | 97 | 65 |

Detailed results are saved in:
- `processed_data/optimization/frequency_patterns/frequency_adjustment_scenario_results.csv`
- `processed_data/optimization/frequency_patterns/frequency_adjustment_scenario_summary.csv`

The simulation generated 5,218 scenario records with no processing errors.

### Interpretation and limitations

The 20% reduction scenario resulted in fewer groups passing the exploratory limits than the 10% scenario. This indicates that some candidate patterns are sensitive to hypothetical departure-slot removal.

This is a mathematical stress test, not an operationally optimized timetable. The simulation does not account for passenger demand, vehicle and driver availability, vehicle blocks, recovery time, transfers, or real-world operating constraints. It does not modify source GTFS files or demonstrate actual cost, waiting-time, or service improvements.

Trip records affected may exceed unique slots removed because multiple trip records can share a departure time. Headways are evaluated within individual pattern-period groups, not across adjacent time-period boundaries.

Delhi results cover only trips with available stop-time records; 7,904 of its 16,562 trip records lack stop_times and are excluded from this analysis.


### Baseline versus simulated frequency comparison

A consolidated comparison was generated for all 10 datasets and both
hypothetical scenarios (10% and 20% fewer departure slots). The evidence
contains 20 dataset-scenario rows. Kochi has no qualifying candidate groups
and is retained in the comparison with zero candidates and unavailable
headway metrics.

For all nine datasets with qualifying candidates, the mean simulated
P90 headway increased relative to baseline in both scenarios. This indicates
larger scheduled gaps under the simulated reductions, not an improvement
in service frequency.

| Measure | 10% fewer slots | 20% fewer slots |
|---|---:|---:|
| Candidate groups tested | 2,609 | 2,609 |
| Groups passing exploratory limits | 2,053 | 1,383 |
| Departure slots removed | 10,057 | 21,312 |
| Estimated trip records affected | 10,260 | 21,693 |
| Worst simulated maximum headway | 50 min | 55 min |

These are mathematical schedule simulations using GTFS departure patterns.
They do not represent implemented timetable changes or actual cancelled
services. Passenger demand, vehicle and driver availability, transfers,
recovery time and operational feasibility were not modelled. Therefore,
this comparison provides a baseline-versus-simulated schedule assessment,
not a measured operational before-and-after outcome.

Evidence file:
`processed_data/optimization/frequency_patterns/baseline_vs_simulated_frequency_comparison_all_datasets.csv`

## 6. Final Milestone 3 status

| Work area | Evidence-based status |
|---|---|
| KMeans route clustering | Evaluated; saved outputs available |
| DBSCAN route clustering | Evaluated; saved outputs available |
| Clustering comparison | Fair comparison report generated |
| XGBoost classification | Evaluated on eligible datasets |
| Random Forest classification | Evaluated on eligible datasets |
| Model validation | Validation summaries and reports saved |
| Saved-model inference | Smoke test and prediction files generated; scope limitations apply |
| Inefficient-route identification | Screening candidates generated |
| Merge suggestions | Candidate screening and schedule validation generated |
| Split suggestions | Structural screening and direction-aware review generated |
| Frequency suggestions | Schedule-based review flags and 10%/20% hypothetical scenario simulation completed across qualifying patterns |
| Schedule activity analysis | Schedule-derived activity profiles generated for all 10 GTFS datasets; not passenger counts |
| Observed passenger-count analysis | Delhi ticketing analysis completed for 969 uniquely mapped routes in the `bus` feed; other nine datasets were not passenger-validated and are outside the current passenger-analysis scope |
| Delhi passenger-schedule comparison | Route-hour comparison generated and reconciled; limited ticket coverage |
| Operational changes | Not implemented |
| Schedule-level baseline vs simulated comparison | Completed for all 10 datasets; hypothetical scenarios only |
| Actual operational before/after measurement | Not completed; requires an approved operational plan and operational data |

## 7. Work still required

The following items remain open. The current evidence does not establish complete real-world passenger demand or operational outcomes across the ten datasets.

1. **Passenger-demand validation across datasets:** Observed ticketing evidence is available for 969 uniquely mapped Delhi `bus` routes (DIMTS and DTC). Passenger validation for the other nine datasets has not been performed and is outside the current scope. The Delhi ticketing file has limited coverage and must not be treated as total network ridership. Do not classify routes as balanced or overcrowded using schedule proxies or incomplete ticket observations alone.
2. **Scheduled-time verification:** Check suspicious trip durations and stop-time gaps against source feeds or operational records. GTFS schedule values alone do not establish actual travel time.
3. **Operational route review:** Obtain agency review of merge and split candidates, including route identity, agency, direction, timetable and service-calendar context. Current candidate outputs are review suggestions, not approved route changes.
4. **Operational feasibility:** Obtain vehicle, driver, recovery-time, transfer and demand constraints before designing an implementable proposed timetable or route plan.
5. **Operational before/after evaluation:** This remains pending until an operationally feasible plan and suitable baseline/outcome data are available. The completed frequency comparison is schedule-level simulation only.

Do not present hypothetical simulations or review candidates as implemented service improvements.

## 8. Evidence file inventory

The accompanying inventory records 23 evidence entries, including file availability and row/column counts.

## Partial Observed Passenger-Count Evidence â€” Delhi (October 2026)

### Data scope and dataset identity

An October 2026 Delhi bus e-ticketing dataset was analyzed separately from GTFS schedule-derived features. The supplied source contains 2,559,899 ticket records. Its `passenger_count` field represents recorded passengers per ticket record.

The relevant GTFS feed is the `bus` dataset. Its `agency.txt` identifies two agencies: Delhi Integrated Multi-Modal Transit System Ltd. (DIMTS) and Delhi Transport Corporation (DTC). This feed is distinct from the separately maintained `delhi-dtc-20feb19` GTFS dataset.

Ticket route labels were mapped to GTFS `route_long_name` values only when the mapping was unique. This does not establish an exact source route ID or route-short-name match. Ambiguous and unmatched labels were not automatically assigned.

### Validated source and route-hour observations

- Source ticket records: 2,559,899
- Source recorded passengers: 2,753,606
- Uniquely mapped ticket records: 1,044,671
- Recorded passengers in uniquely mapped records: 1,123,642
- Uniquely mapped GTFS routes: 969
- Agencies represented: DIMTS and DTC
- Date range: 2026-10-01 to 2026-10-31
- Aggregated route-date-hour records: 194,790
- Route-date-hour file columns: 6

The uniquely mapped records account for 40.8% of records in the supplied ticket file. This is a file-mapping rate, not a measure of network coverage. The source has limited ticket coverage and must not be interpreted as a complete count of Delhi bus passengers.

### Route-level observed ticketing features â€” v3

The validated route-level feature file contains 969 route profiles and 16 columns:

- `processed_data/passenger_demand/delhi_route_observed_ticketing_features_oct2026_v3.csv`

It includes recorded passenger and ticket totals, observed service days, mean/median/maximum passengers per observed day, observed route-date-hour record counts, mean passengers per observed route-date-hour record, distinct observed clock hours, and the busiest observed clock hour.

Observed-day coverage across the 969 route profiles:
- 1â€“5 observed days: 64 routes
- 6â€“10 observed days: 32 routes
- 11â€“20 observed days: 73 routes
- 21â€“24 observed days: 49 routes
- 25â€“31 observed days: 751 routes
- Mean observed days per route: approximately 26.22
- Median observed days per route: 31

These coverage categories describe days with records, not complete hourly or trip-level coverage. Mean passengers per observed day is calculated only over days with records. Mean passengers per observed route-date-hour is calculated only over recorded route-date-hour rows. Missing dates and hours must not be filled with zero or treated as evidence of zero demand.

The v3 file corrects the route-date-hour record count to count actual observed route-date-hour rows. It should be used instead of the earlier v2 feature file.

### GTFS and observed ticketing feature merge â€” v3

The merged feature file is:

- `processed_data/passenger_demand/delhi_bus_route_features_with_observed_ticketing_oct2026_v3.csv`

It contains 2,403 GTFS route profiles and 77 columns:
- 969 GTFS routes matched to observed ticketing features.
- 1,434 GTFS routes have no matched ticketing profile.
- Unmatched passenger fields remain null; they are not converted to zero.
- The merged route count remains 2,403, with unique route IDs.
- Recorded passenger and ticket totals reconcile to the uniquely mapped ticketing source.

This is a feature-enrichment output, not evidence that all 2,403 routes have observed passenger counts.

### Observed hourly pattern

The highest recorded hourly passenger totals in the uniquely mapped records were:
- 09:00 â€” 154,711
- 08:00 â€” 140,418
- 18:00 â€” 103,702
- 19:00 â€” 97,616
- 10:00 â€” 87,367

These are observed ticketing-record patterns only. They do not establish total network demand, overcrowding, or vehicle occupancy.

### Schedule comparison

Observed ticket counts were compared with the `bus` GTFS schedule-activity profiles using GTFS route ID and hour.

Output:
- `external_data/delhi_ticketing_oct2026/delhi_route_hour_passenger_schedule_comparison.csv`

Validation:
- Comparison rows: 36,676
- Schedule and ticket observations: 10,590
- Schedule without ticket observations: 23,041
- Ticket observations without schedule: 3,045
- Duplicate route-hour keys: 0
- Missing route IDs: 0
- Missing hours: 0
- Ticket-record reconciliation: 1,044,671 source and comparison records
- Recorded-passenger reconciliation: 1,123,642 source and comparison passengers

Null values in either side of the outer join indicate that the corresponding source has no matching record. They must not be interpreted as zero passengers or zero scheduled activity. The GTFS schedule profile is not proof that every scheduled trip operated on a specific observed date.

### Schedule intensity versus observed passenger activity

An exploratory route-level association analysis was performed using the merged v3 feature file:

- `processed_data/passenger_demand/delhi_bus_route_features_with_observed_ticketing_oct2026_v3.csv`
- Matched routes analyzed: 969
- Schedule variable: `mean_scheduled_trips_per_active_service_day`
- Observed passenger variable: `mean_passengers_per_observed_day`

#### Correlation results

| Route group | Routes | Pearson r | Pearson 95% CI | Spearman rho | Spearman 95% CI | Log-passenger Pearson r | Log Pearson 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|
| All matched routes | 969 | 0.3990 | 0.3235 to 0.4788 | 0.3336 | 0.2713 to 0.3969 | 0.3750 | 0.3095 to 0.4371 |
| DIMTS | 396 | 0.1548 | 0.0886 to 0.2518 | 0.3110 | 0.2126 to 0.4063 | 0.1782 | 0.0705 to 0.2710 |
| DTC | 573 | 0.4732 | 0.3793 to 0.5682 | 0.4109 | 0.3323 to 0.4826 | 0.4687 | 0.3958 to 0.5352 |
| At least 25 observed days | 751 | 0.4156 | 0.3294 to 0.5052 | 0.3839 | 0.3151 to 0.4474 | 0.4286 | 0.3612 to 0.4909 |

Confidence intervals were estimated using 2,000 route-level bootstrap resamples with random seed 42. The DIMTS, DTC and at-least-25-day groups were analyzed separately.

#### Descriptive schedule-intensity bands

| Schedule-intensity band | Routes | Mean observed passengers per observed day | Median observed passengers per observed day |
|---|---:|---:|---:|
| Low | 347 | 19.56 | 6.42 |
| Medium | 343 | 24.21 | 10.29 |
| High | 279 | 77.03 | 43.74 |

The bands use the `bus` classifier metadata thresholds (q33 = 14 and q67 = 38) as descriptive schedule-intensity boundaries. They are not passenger-demand classes or predictions from a passenger-trained model.

#### Interpretation and limitations

The overall Pearson correlation indicates a moderate positive association between scheduled-service intensity and observed daily passenger activity in the 969 matched route profiles. The association differs by agency: it is stronger for DTC than DIMTS. Spearman correlations are also positive, indicating a positive rank-based association.

The passenger distribution is strongly right-skewed: mean observed passengers per observed day is 37.76, while the median is 10.58. The correlation results should therefore be interpreted alongside the rank-based and log-transformed results.

These are exploratory observational associations, not causal effects. They do not establish that additional scheduled trips cause increased ridership, that schedules were operated as published, or that any route is overcrowded or under-served. The bootstrap intervals describe route-level resampling uncertainty and do not correct for incomplete ticket coverage, route-mapping limitations, agency-level clustering, or schedule-versus-operated-service differences.

The existing classifier remains schedule-based. Passenger observations were not added to its training target or used to claim passenger-demand prediction performance.

### Additional summary outputs

- `external_data/delhi_ticketing_oct2026/delhi_observed_hourly_passenger_summary.csv`
- `external_data/delhi_ticketing_oct2026/delhi_observed_daily_passenger_summary.csv`
- `external_data/delhi_ticketing_oct2026/delhi_observed_agency_passenger_summary.csv`

### Limitations and milestone status

Observed passenger-count analysis in this milestone is limited to the Delhi `bus` feed (DIMTS and DTC). The other nine datasets have not been passenger-validated; no all-ten-dataset passenger-demand claim is made.

The ticket file has limited coverage and is not a complete ridership census. Route-label mapping is based on unique `route_long_name` matches, not a universal exact source-ID mapping. The schedule comparison is contextual and does not establish actual operated service, passenger load, occupancy, or overcrowding.

No operational route changes or measured before/after operational outcomes are established by this analysis. These results must not be used to claim that routes are balanced or overcrowded.

**Status:** Delhi observed ticketing analysis, route-level feature integration, and exploratory schedule-to-passenger correlation analysis completed for 969 uniquely mapped routes. Passenger validation of the other nine datasets is outside the current scope. Operational implementation and actual before/after evaluation remain pending.
