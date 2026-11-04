# Milestone 3 – Week 5 Progress Report

**Project:** RouteRanker – AI-Powered Public Transit Route Optimization  
**Dataset focus:** Telangana TGSRTC GTFS  
**Status:** Work in progress

## 1. Clustering Models

### KMeans

Evaluated the existing three-cluster KMeans assignments using six route-level scheduled-service features.

Two existing assignment files were evaluated because their cluster assignments differ for two routes.

| Assignment file | Silhouette Score | Davies-Bouldin Index | Calinski-Harabasz Score |
|---|---:|---:|---:|
| telangana_route_clusters.csv | 0.3653 | 1.1202 | 249.00 |
| telangana_clusters.csv | 0.3657 | 1.1137 | 250.12 |

### DBSCAN

Tested multiple epsilon values with min_samples=5.

| Epsilon | Clusters | Noise Routes | Noise % | Silhouette Score |
|---|---:|---:|---:|---:|
| 0.5 | 13 | 313 | 30.36% | 0.1504 |
| 0.75 | 5 | 107 | 10.38% | 0.2372 |
| 1.0 | 3 | 50 | 4.85% | 0.3762 |
| 1.25 | 2 | 30 | 2.91% | 0.3788 |
| 1.5 | 2 | 15 | 1.45% | 0.3709 |
| 2.0 | 2 | 10 | 0.97% | 0.3673 |

## 2. KMeans vs DBSCAN

Compared both algorithms on identical non-noise route subsets.

- DBSCAN with epsilon 1.0 achieved a silhouette score of 0.3762 on 981 routes.
- KMeans achieved silhouette scores of 0.3683 and 0.3710 on the same subset, depending on the assignment file.
- DBSCAN with epsilon 1.25 achieved a silhouette score of 0.3788 on 1,001 routes.
- DBSCAN results were evaluated after excluding noise routes. Therefore, these scores alone do not establish a definitive winning model.

No final clustering algorithm has been selected yet.

## 3. DBSCAN Cluster Profile – Epsilon 1.0

| Cluster | Routes | Mean Scheduled Trips | Mean Stops |
|---|---:|---:|---:|
| Noise (-1) | 50 | 283.36 | 186.86 |
| 0 | 758 | 36.90 | 66.13 |
| 1 | 218 | 2.63 | 24.96 |
| 2 | 5 | 435.80 | 184.00 |

These groups describe scheduled-service patterns, not passenger demand or actual overcrowding.

## 4. Classification Data Assessment

Inspected training feature columns across the ten available GTFS datasets.

Available features include:
- Total scheduled trips
- Scheduled trips per active service day
- Trip duration
- Stops served
- Departure-hour distributions

No passenger counts, occupancy percentages, or actual overcrowding labels were identified in the inspected training feature columns.

Random Forest and XGBoost classification for passenger-load prediction are therefore not yet supported by the available inspected data. A schedule-based proxy classification requires mentor approval and must be clearly distinguished from passenger-demand prediction.

## 5. Travel-Time Validation

The validation investigation identified:
- Zero invalid sequences, arrival times, and departure times in the reported checks.
- Telangana contains 445 arrival and 445 departure records with hour fields exceeding GTFS's two-digit maximum.
- Extremely long scheduled trips and large stop-time gaps were flagged for review.
- The source cause has not been confirmed. Original GTFS files were not modified.

## 6. Current Status

Completed:
- KMeans evaluation
- DBSCAN parameter experiments
- DBSCAN cluster profiling
- Fair-subset KMeans vs DBSCAN comparison
- Initial classification-target assessment
- Travel-time validation investigation

Pending:
- Final clustering configuration selection
- Mentor decision on acceptable classification targets
- Remaining Week 5 model validation
- Week 6 inference on unseen data
- Route optimization suggestions
- Before-and-after scheduled-service metric comparison

**Important:** All current clustering interpretations are based on scheduled GTFS service data. They do not represent measured passenger occupancy or demand.
