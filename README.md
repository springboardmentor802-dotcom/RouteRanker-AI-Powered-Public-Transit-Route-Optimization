# RouteRanker-AI-Powered-Public-Transit-Route-Optimization

An AI and machine learning project focused on analyzing public transit data, identifying potentially inefficient bus routes, and developing data-driven route optimization recommendations across Indian cities.

**Developer:** Pranav Rajput  
**Development Branch:** `student-pranav-rajput`  
**Development Environment:** Google Colab  
**Current Progress:** Milestone 1 completed — Weeks 1 and 2  
**Project Status:** In development

---

## 1. Project Overview

RouteRanker aims to use public transit data and machine learning techniques to analyze bus routes and identify potential inefficiencies, including underutilized routes, overlapping services, and possible overcrowding.

The planned system will generate recommendations such as adjusting trip frequency, modifying route configurations, and identifying opportunities to improve public transportation efficiency.

An interactive dashboard is planned to help users explore route characteristics, model predictions, and optimization recommendations.

## 2. Project Objectives

- Collect and analyze General Transit Feed Specification (GTFS) data.
- Clean and validate transit datasets.
- Engineer time-based and route-level features.
- Explore route usage patterns and identify potential inefficiencies.
- Apply machine learning techniques to analyze and classify route performance.
- Generate data-driven route optimization recommendations.
- Develop an interactive dashboard for visualization and decision support.

## 3. Dataset and Data Sources

**Planned primary source:** Lepton Software — India Transit Data.

Dataset reference: [India Transit Data — Lepton Software](https://datarade.ai/data-products/india-transit-data-railways-metro-and-public-buses-routes-lepton-software)

The project brief targets GTFS datasets covering 23 Indian cities. My current implementation has processed data for **one city**; the remaining city feeds are future expansion work.

### GTFS Files

| File | Purpose |
|---|---|
| `routes.txt` | Route identifiers and route information |
| `trips.txt` | Trips associated with routes |
| `stop_times.txt` | Stop sequences and scheduled arrival/departure times |
| `stops.txt` | Stop identifiers and geographical locations |
| `calendar.txt` | Service operating schedules |
| `frequencies.txt` | Optional frequency-based service information |
| `shapes.txt` | Optional geographical route shapes |

The availability of individual files depends on the GTFS feed being processed.

## 4. Technology Stack

### Implemented environment

- Python
- Google Colab
- Pandas
- NumPy
- Python standard libraries, including `pathlib` and `zipfile`

### Planned technologies

- **Machine learning:** Scikit-learn, XGBoost
- **Data visualization:** Matplotlib, Seaborn, Plotly
- **Geospatial analysis:** GeoPandas, Folium
- **Dashboard:** Streamlit or Dash
- **Version control:** Git and GitHub

The planned technologies will be integrated as required by subsequent milestones.

## 5. Project Workflow

1. Data collection and initial inspection
2. Data cleaning and feature engineering
3. Exploratory Data Analysis (EDA)
4. Data preprocessing
5. Machine learning model development
6. Model inference and route optimization
7. Dashboard development and visualization
8. Reporting and deployment

---

## 6. Milestone Progress

### Milestone 1 — Data Collection and Feature Engineering

**Duration:** Weeks 1–2  
**Status:** Completed

#### Week 1 — GTFS Data Collection and Initial Inspection

Completed work:

- Set up the Python environment in Google Colab.
- Imported the required data-processing libraries.
- Loaded and inspected GTFS data for one city.
- Examined the relevant GTFS files and dataset structure.
- Performed initial data inspection to prepare for cleaning and feature engineering.

#### Week 2 — Data Cleaning and Feature Engineering

Completed work:

- Checked for missing values and data-quality issues.
- Performed the implemented data-cleaning and validation operations.
- Created time-based features, including hour-of-day and weekday/weekend classifications.
- Aggregated passenger or stop-usage information for route-level analysis.
- Constructed basic route profiles, including route length and trip frequency.
- Validated the resulting data after processing.

The completed work is maintained in my Google Colab notebook. The precise implementation and outputs should be verified against the corresponding notebook cells.

### Milestone 2 — Exploratory Data Analysis and Data Processing

**Status:** Planned — Weeks 3–4

Planned tasks:

- Analyze route usage patterns and high-traffic time windows.
- Visualize hourly usage and route-density patterns where supporting data is available.
- Investigate potentially overlapping and underutilized routes.
- Normalize or scale numerical features.
- Encode categorical variables where needed.
- Prepare datasets for machine learning.
- Establish appropriate training and validation datasets.

### Milestone 3 — Model Selection, Training and Inference

**Status:** Planned — Weeks 5–6

Planned tasks:

- Experiment with K-Means and DBSCAN clustering.
- Evaluate Random Forest and XGBoost models for route-performance classification.
- Select appropriate evaluation metrics and validate model performance.
- Apply trained models to identify potentially inefficient routes.
- Generate route optimization recommendations.
- Compare existing and simulated route-performance metrics.

### Milestone 4 — Visualization and Final Report

**Status:** Planned — Weeks 7–8

Planned tasks:

- Develop an interactive Streamlit or Dash dashboard.
- Visualize route clusters and model predictions.
- Display route optimization scenarios and metric comparisons.
- Document system architecture and model outcomes.
- Prepare the final technical report and stakeholder presentation.

---

## 7. Repository Structure

The repository currently contains the original project files and my Colab notebook.

```text
RouteRanker-AI-Powered-Public-Transit-Route-Optimization/
├── .gitignore
├── LICENSE
├── README.md
└── RouterRankAi.ipynb
```

The notebook contains the implementation of my current Milestone 1 work.

As the project develops, additional scripts, documentation, and other project assets may be organized into dedicated directories.

## 8. Development Environment and Workflow

My current development workflow uses Google Colab for Python development and GitHub for version control and mentor review.

### Individual Branch

```text
student-pranav-rajput
```

### Workflow

1. Develop and test code in Google Colab.
2. Save notebook updates to my individual GitHub branch.
3. Review the uploaded changes and commit history.
4. Submit a pull request for mentor review.
5. Incorporate feedback before changes are merged into `main`.

Development work is maintained separately from the shared `main` branch.

## 9. Expected Outcomes

The intended final system aims to provide:

- Clearer identification of potentially inefficient bus routes.
- Insights into route usage and service patterns.
- Data-driven recommendations for route and frequency adjustments.
- Machine learning-based route analysis.
- An interactive interface for exploring findings and recommendations.
- Documented and reproducible data-processing and modeling workflows.

These are project goals; final performance and effectiveness will be evaluated after model development and testing.

## 10. Current Focus and Next Steps

Milestone 1 is complete for the currently processed city, covering GTFS inspection, data cleaning, validation, temporal features, usage aggregation, and basic route profiles.

The next milestone focuses on **Exploratory Data Analysis and Data Processing**.

Immediate next steps:

1. Analyze the cleaned dataset and engineered features.
2. Explore temporal and route-level patterns.
3. Create suitable visualizations.
4. Identify useful features for subsequent machine learning experiments.
5. Prepare the data for model training and validation.

---

## Project Information

- **Project:** RouteRanker — AI-Powered Public Transit Route Optimization
- **Developer:** Pranav Rajput
- **Branch:** `student-pranav-rajput`
- **Current Milestone:** Milestone 1 — Completed
- **Next Milestone:** Milestone 2 — Planned
