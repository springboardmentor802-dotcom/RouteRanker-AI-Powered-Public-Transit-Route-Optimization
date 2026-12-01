# Milestone 3 – Modelling and Evaluation Progress Report

**Project:** RouteRanker – AI-Powered Public Transit Route Optimization
**Dataset focus:** Delhi combined DTC/DIMTS bus GTFS and October 2026 observed ticketing data
**Status:** Delhi modelling evidence completed; operational validation remains pending

## 1. Scope

The current RouteRanker project is focused on Delhi because it is the dataset with the observed passenger ticketing records used in the current analysis.

Milestone 3 evaluates three distinct tasks:

1. Route clustering using GTFS-derived route features.
2. Passenger-count regression using mapped ticketing observations.
3. Classification of GTFS-derived scheduled-service intensity.

These tasks have different targets and must not be interpreted interchangeably. In particular, scheduled-service intensity is not passenger demand, occupancy or overcrowding.

## 2. Route Clustering

The Delhi route clustering analysis produced three KMeans clusters across 2,403 routes.

The recorded clustering summary for the Delhi `bus` dataset reports:

- Routes evaluated: 2,403
- Number of clusters: 3
- Silhouette score: approximately 0.2785

The cluster profiles describe differences in schedule-derived route characteristics, including scheduled trips, trip duration, stops served and route distance.

The clusters are exploratory groupings. They do not independently establish route efficiency, passenger demand, or operational suitability for merging or removal.

The clustering outputs include:

- `processed_data/clustering_results/bus_clusters.csv`
- `processed_data/clustering_results/bus_cluster_profiles.csv`
- `processed_data/clustering_results/clustering_summary.csv`
- `processed_data/route_clusters.png`

DBSCAN was also explored in the wider Delhi route-analysis work. Its results are discussed in the Delhi final project report. Earlier Telangana DBSCAN parameter results are historical and are not used as Delhi evidence in this document.

## 3. Passenger-Count Regression

### 3.1 Target and data

The regression task predicts `recorded_passengers` from observed ticketing route-hour records.

The modelling dataset contains:

- Training period: 1–24 October 2026
- Test period: 25–31 October 2026
- Training rows: 149,726
- Test rows: 45,064
- Training routes: 961
- Test routes: 927

Only route-hour rows with observed ticketing records were used as labelled passenger observations. Missing ticket observations were not treated as zero passenger demand.

The target represents passengers recorded in the available ticketing transactions. It is not necessarily a complete count of all boardings.

### 3.2 Model evaluation

| Model | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|
| Route-hour historical baseline | 2.4599 | 4.3484 | 0.7587 |
| Weekday/weekend calendar baseline | 2.3366 | 3.9829 | 0.7976 |
| Random Forest | 3.0990 | 5.3999 | 0.6279 |
| XGBoost | 3.3480 | 6.4774 | 0.4646 |

The weekday/weekend calendar baseline achieved the best test results among the evaluated approaches. It improved on the route-hour historical baseline by approximately 5% in MAE and 8.4% in RMSE.

The evaluated Random Forest and XGBoost models did not outperform the calendar baseline. The simpler baseline is therefore the strongest measured approach in this experiment.

### 3.3 Generalization limitation

Only 9 test observations across 8 routes belonged to routes not present in training. This is too small a sample for a reliable unseen-route generalization claim.

### 3.4 Outputs

The training script is:

`scripts/train_delhi_passenger_demand.py`

The main outputs are stored under:

`processed_data/delhi_passenger_demand/`

These include model evaluation metrics, test predictions, metadata and saved model artifacts.

## 4. Scheduled-Service Intensity Classification

This classification experiment is separate from passenger-count regression.

The target is:

`mean_scheduled_trips_per_active_service_day`

It measures GTFS-derived scheduled-service intensity. It is not a passenger-demand or passenger-load target.

### 4.1 Dataset and class boundaries

- Training routes: 1,922
- Validation routes: 481
- Training/validation split: 80:20
- Low/Medium boundary (training q33): 14
- Medium/High boundary (training q67): 38

The class thresholds were calculated from the training data.

The six input features were:

- Mean trip duration
- Median trip duration
- Distinct stops served
- Mean departure hour
- Mean straight-line trip distance
- Median straight-line trip distance

### 4.2 Model results

| Model | Accuracy | Balanced Accuracy | Macro F1 |
|---|---:|---:|---:|
| XGBoost | 53.01% | 52.52% | 52.28% |
| Random Forest | 49.06% | 48.73% | 48.80% |

The results indicate moderate classification performance. The model may support exploratory schedule-based screening, but its predictions should not be treated as definitive route labels or operational recommendations.

The classification outputs are stored under:

`processed_data/classification_evaluation/`

The target remains a schedule-derived proxy, not observed passenger demand, occupancy, crowding or overcrowding.

## 5. Schedule Validation Findings

The Delhi GTFS travel-time validation summary reports:

- Invalid stop sequences: 0
- Invalid arrival/departure time records: 0
- Time-order issues: 0
- Missing or negative trip durations: 0
- Trips longer than 12 hours: 5
- Trips with stop-time gaps greater than 60 minutes: 1,342

The flagged long trips and stop-time gaps require contextual review. A review flag does not automatically mean that a GTFS record is invalid.

GTFS times can extend beyond 24:00 to represent service after midnight. Such values must not be rejected solely because the hour exceeds 23.

## 6. Interpretation and Limitations

- GTFS describes scheduled service, not proof that a vehicle operated.
- Ticketing records cover only uniquely mapped transactions; the mapped records are not the complete source dataset.
- Recorded ticket passengers are not necessarily a complete boarding count.
- The regression test covers a later period in the same October 2026 dataset; it is not an independent external dataset evaluation.
- The unseen-route test sample is too small for a strong generalization claim.
- Scheduled-service intensity classification is not passenger-load prediction.
- Clustering and classification are exploratory analytical tools, not standalone operational decision systems.
- No route changes have been implemented or operationally validated.
- No measured before-and-after service or passenger outcomes are available.

## 7. Current Milestone Status

### Completed analytical work

- Delhi route clustering and cluster profiling.
- Passenger-count regression dataset preparation.
- Historical and weekday/weekend calendar baseline evaluation.
- Random Forest and XGBoost passenger-count model evaluation.
- Scheduled-service intensity classification using a training-derived target.
- Classification evaluation for XGBoost and Random Forest.
- Delhi GTFS schedule validation and review-flag generation.
- Saved modelling outputs and evaluation evidence.

### Remaining work

- Reconcile the milestone documentation with the final Delhi project report and dashboard.
- Complete the final evidence and reproducibility checks.
- Review route-screening and optimization scenarios without presenting simulations as implemented changes.
- Complete final project packaging, deployment checks and presentation material.
- Obtain operational data and validation before making real-world service-change claims.

## 8. Conclusion

Milestone 3 produced Delhi-specific evidence for route clustering, passenger-count regression and scheduled-service intensity classification. The weekday/weekend calendar baseline performed best in the passenger-count test, while the classification results were moderate and apply only to a GTFS-derived service-intensity target.

The findings support further evidence-based route investigation. They do not demonstrate actual vehicle operations, passenger occupancy, implemented route changes or measured optimization benefits.
