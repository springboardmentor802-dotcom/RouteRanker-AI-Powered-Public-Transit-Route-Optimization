# RouteRanker — AI-Powered Public Transit Route Optimization

**Developer:** Pranav Rajput  
**Individual Branch:** `student-pranav-rajput`  
**Development Environment:** Google Colab  
**Dataset Coverage:** Delhi GTFS  
**Current Progress:** Milestones 1, 2 and 3 — Weeks 1–6 completed  
**Project Status:** In Development

---

## 1. Project Overview

RouteRanker is an AI-powered public transit route optimization project designed to analyze public transportation networks using GTFS (General Transit Feed Specification) data and machine learning techniques.

The project aims to identify potentially inefficient, underutilized, overlapping, and irregularly scheduled bus routes.

By combining exploratory data analysis, route-level feature engineering, clustering, classification, and timetable analysis, RouteRanker aims to generate data-driven insights for improving public transit operations.

The project also explores hypothetical timetable improvement scenarios to evaluate how additional scheduled trips could reduce large service gaps.

## 2. Project Objectives

- Analyze public transit data using GTFS datasets.
- Identify route usage patterns and scheduled-service characteristics.
- Perform exploratory data analysis and geographical route-density analysis.
- Engineer meaningful temporal and route-level features.
- Identify potentially overlapping and low-frequency routes.
- Apply machine learning algorithms for route clustering and classification.
- Compare model performance using appropriate evaluation metrics.
- Generate route-level predictions and timetable analysis.
- Develop an interactive dashboard for presenting optimization insights.

## 3. Dataset and Data Sources

**Dataset:** Delhi GTFS Public Transit Data

**Target project coverage:** 23 Indian cities, as specified in the project brief.

**Current implementation:** One city — Delhi.

The notebook works with the following GTFS files:

| File | Description |
|---|---|
| `routes.txt` | Route identifiers and information |
| `trips.txt` | Trips associated with routes |
| `stop_times.txt` | Scheduled arrival and departure information |
| `stops.txt` | Stop identifiers and geographical coordinates |
| `calendar.txt` | Service operating schedules |

### Dataset Statistics

| Dataset | Records |
|---|---:|
| Routes | 2,403 |
| Trips | 89,393 |
| Stop Times | 3,724,320 |

The dataset contains route information from two agencies:

- DTC
- DIMTS

These statistics describe the dataset processed in the current notebook.

## 4. Technology Stack

### Programming and Development
- Python
- Google Colab
- Pandas
- NumPy

### Data Analysis and Visualization
- Matplotlib
- Seaborn

### Machine Learning
- Scikit-learn
- XGBoost

### Data Preprocessing
- RobustScaler
- OneHotEncoder
- Train-Test Split

### Version Control
- Git
- GitHub

### Planned Dashboard Technologies
- Streamlit or Dash
- Plotly
- Folium

---

# 5. Project Workflow

The project follows the Machine Learning Life Cycle:

1. Data Collection
2. Data Cleaning
3. Exploratory Data Analysis (EDA)
4. Feature Engineering
5. Data Preprocessing
6. Model Selection and Training
7. Model Evaluation
8. Inference and Route Analysis
9. Route Optimization Scenario Analysis
10. Dashboard Development and Deployment

---

# 6. Milestone Progress

## Milestone 1 — Data Collection and Feature Engineering

**Weeks:** 1–2  
**Status:** Completed and previously submitted for mentor review.

### Week 1 — GTFS Data Collection and Initial Inspection

Completed activities:

- Set up the Python environment in Google Colab.
- Imported required Python libraries.
- Loaded and inspected GTFS datasets.
- Examined routes, trips, stops, stop times and calendar information.
- Investigated dataset structure, columns and data types.
- Performed initial data-quality checks.

### Week 2 — Data Cleaning and Feature Engineering

Completed activities:

- Inspected missing values and inconsistent records.
- Performed data cleaning and validation.
- Created temporal features such as hour of day and weekday/weekend classification.
- Aggregated passenger or stop-usage information as available in the dataset.
- Developed route-level profiles.
- Calculated route distance and trip-frequency characteristics.
- Validated the processed datasets.

---

## Milestone 2 — Exploratory Data Analysis and Data Processing

**Weeks:** 3–4  
**Status:** Completed.

### Week 3 — Exploratory Data Analysis

Completed activities:

**1. Route Activity Analysis**
- Analyzed scheduled trips across 2,403 routes.
- Investigated route activity and service distribution.
- Identified routes with lower scheduled-trip counts.

**2. Hourly Scheduled-Service Analysis**
- Analyzed departure patterns by hour.
- Identified 16:00 as the busiest departure hour, with 13,970 scheduled trips in the processed feed.
- Compared scheduled trips and active routes across hours.

**3. Agency-wise Analysis**
- Compared route distribution between DTC and DIMTS.
- Identified 1,225 DTC routes and 1,178 DIMTS routes.

**4. Route Distance Analysis**
- Calculated estimated trip distances.
- Investigated the longest and shortest routes.
- Analyzed the relationship between estimated distance and scheduled trips.

**5. Route Overlap Analysis**
- Generated route stop sets.
- Calculated shared-stop overlap using Jaccard similarity.
- Compared ordered stop sequences.
- Identified potential identical route patterns.

**6. Geographic Route-Density Analysis**
- Analyzed the number of distinct routes serving each stop.
- Generated a geographic route-density heatmap.
- Identified the top 20 route-density stops.

### Week 4 — Feature Selection and Data Preprocessing

Completed activities:

- Inspected existing route-level feature datasets.
- Created a consolidated master route dataset.
- Examined numerical and categorical features.
- Investigated redundant distance features.
- Removed unnecessary and redundant model columns.
- Inspected duplicate feature records while preserving original route IDs.
- Prepared separate clustering and classification datasets.
- Investigated missing values, infinite values, skewness and potential outliers using IQR.
- Applied RobustScaler to numerical features.
- Applied OneHotEncoder to categorical features.
- Prepared training and validation datasets using stratified splitting.
- Saved preprocessing objects and datasets.
- Validated feature-label alignment and route-ID separation.

**Final preprocessing validation:**
- 2,403 unique routes.
- 80% training and 20% validation split.
- No overlap between training and validation route IDs.
- No missing values in the validated exported datasets.

---

## Milestone 3 — Model Selection, Training and Inference

**Weeks:** 5–6  
**Status:** Completed.

### Week 5 — Model Development and Evaluation

Two major machine learning approaches were implemented.

#### A. Clustering Models

**1. K-Means Clustering**

- Applied K-Means clustering to route-level features.
- Used the Elbow Method and Silhouette Score for cluster selection.
- Selected K = 2.
- Analyzed route clusters and their feature profiles.
- Saved the trained model and route-cluster assignments.

Recorded silhouette score: **0.5392**

**2. DBSCAN Clustering**

- Applied DBSCAN for density-based route grouping.
- Used the k-distance graph to investigate parameter selection.
- Compared different epsilon values.
- Selected `eps = 1.5` and `min_samples = 5` for the final model.
- Analyzed cluster distributions and noise routes.

Recorded comparison silhouette score: **0.5262**

#### B. Classification Models

**1. Random Forest Classifier**

- Trained a Random Forest classification model.
- Used 300 estimators.
- Applied class weighting to handle class imbalance.
- Evaluated predictions using accuracy, balanced accuracy, precision, recall and F1-score.
- Generated a classification report and confusion matrix.
- Analyzed feature importance.

**2. XGBoost Classifier**

- Implemented multiclass classification using XGBoost.
- Used LabelEncoder for target encoding.
- Applied sample weights to address class imbalance.
- Trained and evaluated the model on validation data.
- Generated classification reports and feature-importance outputs.

### Classification Model Comparison

| Evaluation Metric | Random Forest | XGBoost |
|---|---:|---:|
| Accuracy | 83.78% | 77.96% |
| Balanced Accuracy | 64.51% | 76.36% |
| Macro F1 | 65.89% | 68.67% |
| Weighted F1 | Recorded in notebook | Recorded in notebook |

Both models were compared to understand their performance across the service-activity categories.

Random Forest achieved higher overall accuracy, while XGBoost achieved higher balanced accuracy and macro F1 in the recorded validation results.

### Model Artifacts

The notebook saves the following model artifacts in its output directory:

- `kmeans_model.pkl`
- `dbscan_model.pkl`
- `random_forest_model.pkl`
- `xgboost_model.pkl`
- `xgboost_label_encoder.pkl`

Additional CSV files contain route assignments, model predictions, classification reports, feature importance and model comparisons.

---

### Week 6 — Inference, Route Analysis and Optimization Scenarios

Completed activities:

**1. Inference Readiness**
- Reloaded trained models and preprocessing objects.
- Verified the availability of clustering and classification models.
- Prepared model input features for all 2,403 routes.

**2. Route Classification Inference**
- Generated predictions using Random Forest and XGBoost.
- Compared model predictions across all routes.
- Identified 2,090 routes where both classifiers agreed.
- Identified 313 routes where their predictions differed.

**3. Combined Model Analysis**
- Combined classification predictions with K-Means cluster assignments.
- Analyzed route-level model outputs.
- Inspected the relationship between route clusters and predicted service-activity categories.

**4. Duplicate Route Investigation**
- Examined potential identical route patterns.
- Compared shared stop sequences.
- Investigated timetable compatibility and departure-time overlaps.
- Prepared high-priority duplicate-route assessment candidates.

**5. Low-Frequency Route Analysis**
- Identified 300 lower scheduled-activity routes for review.
- Analyzed routes with one or multiple scheduled trips.
- Investigated first-stop departure times.
- Examined service gaps and possible split-window operating patterns.

**6. Timetable Gap Analysis**
- Calculated gaps between consecutive departures.
- Investigated circular timetable gaps.
- Examined multiple operating windows.
- Performed gap-threshold sensitivity analysis.
- Identified 123 high-priority timetable-gap candidates using the selected analysis criteria.

**7. Hypothetical Timetable Improvement Simulation**

A scenario-based analysis was performed on the 123 high-priority timetable candidates.

| Metric | Before | After Simulation |
|---|---:|---:|
| Routes evaluated | 123 | 123 |
| Average largest timetable gap | 7.69 hours | 4.31 hours |

**Recorded results:**
- Average gap reduction: 3.38 hours.
- Relative reduction in average largest gap: 43.95%.

This is a hypothetical simulation based on additional scheduled trips. It is not a confirmed real-world operational improvement.

---

# 7. Repository Structure

The current GitHub repository contains the notebook and original repository files.

```text
RouteRanker-AI-Powered-Public-Transit-Route-Optimization/
│
├── .gitignore
├── LICENSE
├── README.md
└── RouterRankAi.ipynb
```

The notebook contains the implementation for Weeks 1–6.

Model files, preprocessing objects and analytical CSV outputs are generated in the notebook's Google Colab output directory. They are not currently listed as committed repository files.

---

# 8. GitHub Development Workflow

My individual development branch:

```text
student-pranav-rajput
```

Development workflow:

1. Develop and test code in Google Colab.
2. Save notebook updates to my individual GitHub branch.
3. Verify the uploaded notebook and commit history.
4. Update project documentation.
5. Submit changes through a pull request.
6. Incorporate mentor feedback before merging into `main`.

All personal development changes are maintained on the individual branch.

---

# 9. Remaining Milestone

## Milestone 4 — Visualization and Final Report

**Weeks:** 7–8  
**Status:** Planned / Pending.

Planned activities:

- Develop an interactive Streamlit or Dash dashboard.
- Visualize route clusters and classification results.
- Display route-density and route-overlap insights.
- Present low-frequency routes and timetable-gap candidates.
- Visualize hypothetical timetable improvement scenarios.
- Develop interactive route-level analysis.
- Prepare the final project report and technical documentation.
- Evaluate and document the overall system.

---

# 10. Current Project Summary

| Milestone | Weeks | Status |
|---|---|---|
| Milestone 1: Data Collection and Feature Engineering | 1–2 | Completed |
| Milestone 2: EDA and Data Processing | 3–4 | Completed |
| Milestone 3: Model Selection, Training and Inference | 5–6 | Completed |
| Milestone 4: Visualization and Final Report | 7–8 | Pending |

## Current Development Focus

The first six weeks of RouteRanker development have been completed in the Google Colab notebook.

The current implementation includes GTFS analysis, route-level feature engineering, clustering, classification, model inference, route-overlap investigation and hypothetical timetable improvement analysis.

The next focus is developing the interactive visualization interface and preparing the final technical report.

---

**Project:** RouteRanker — AI-Powered Public Transit Route Optimization  
**Developer:** Pranav Rajput  
**Branch:** `student-pranav-rajput`  
**Completed Development:** Weeks 1–6  
**Upcoming Work:** Weeks 7–8
