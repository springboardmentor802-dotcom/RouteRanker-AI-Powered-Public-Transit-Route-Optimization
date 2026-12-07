<div align="center">

# RouteRanker

### AI-Powered Public Transit Route Optimization

Analyze public-transit networks, discover route patterns, and explore data-driven optimization opportunities.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io/)
[![Machine Learning](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Status](https://img.shields.io/badge/Project-Academic%20%2F%20Prototype-6A5ACD)]()

</div>

---

## 📌 Project Overview

**RouteRanker** is a data-driven public-transit analysis and route-optimization prototype. It uses General Transit Feed Specification (**GTFS**) data to examine routes, trips, stops, stop times, service calendars, and geographical information across multiple Indian transit datasets.

The project combines data processing, feature engineering, exploratory data analysis (EDA), machine-learning workflows, route comparison, and an interactive **Streamlit dashboard**. It helps users investigate scheduled service patterns and identify routes or route pairs that may warrant further operational review.

> **Important:** RouteRanker primarily analyzes scheduled GTFS and network data. Unless passenger-count or observed operational data is supplied, scheduled trips and stop events must not be interpreted as actual passenger demand, occupancy, congestion, or measured real-world efficiency. Recommendations are decision-support candidates, not automatic instructions to change public services.

## 🎯 Project Objectives

- Analyze public-transit routes, trips, stops, and scheduled service patterns.
- Build route-level features from GTFS source tables.
- Explore schedule-based indicators associated with route utilization.
- Group routes with similar characteristics using clustering.
- Identify route pairs with shared stops for possible merge review.
- Flag long routes for further split analysis.
- Train and evaluate machine-learning models for route-related predictions.
- Present analysis, comparisons, and visual insights through a Streamlit dashboard.
- Support transparent, human-reviewed planning decisions.

## ✨ Application Features

| Feature | Description |
|---|---|
| Data upload and pipeline | Load GTFS ZIP or supported CSV data and prepare it for analysis. |
| Route overview | Explore route-level information and operational indicators. |
| Utilization analysis | Review routes using schedule-derived indicators. |
| K-Means clustering | Group routes using selected operational features. |
| DBSCAN clustering | Explore density-based clusters, including geographical stop clusters. |
| Merge candidates | Identify route pairs with shared-stop patterns for further review. |
| Split candidates | Flag long routes for additional split analysis. |
| Regression and classification | Train and inspect route-related prediction models. |
| Impact analysis | Compare baseline and simulated trip-frequency scenarios. |
| Geographical map | Explore route stops using available coordinates. |
| Explainability | Inspect feature importance and SHAP-related results where supported. |
| Interactive visualizations | Explore charts, tables, and downloadable results. |

The exact output of each feature depends on the uploaded data, available columns, selected settings, and successful execution of the backend pipeline.

## 🔄 Project Workflow

```text
GTFS ZIP / Supported CSV Data
              |
              v
      Data Loading & Validation
              |
              v
       Data Preprocessing
              |
              v
       Feature Engineering
              |
              v
 Exploratory Data Analysis (EDA)
              |
              v
       Route-Level Dataset
              |
              v
        Machine Learning
     /          |           \
Clustering  Regression  Classification
     \          |           /
              v
 Route Inference & Candidate Analysis
   - Frequency review
   - Shared-stop merge candidates
   - Long-route split candidates
              |
              v
 Scenario Comparison & Explainability
              |
              v
       Streamlit Dashboard
              |
              v
          Human Review
```

## 🗺️ Dataset and Data Sources

The project uses GTFS-based public-transit information from five source datasets:

- Andhra Pradesh
- Delhi
- Mumbai
- Pune
- Telangana

### Source references

| Dataset | Source |
|---|---|
| Delhi Bus GTFS | [Ethan C. — Delhi GTFS](https://ethanc8.github.io/delhi-gtfs/bus.zip) |
| Mumbai GTFS | [Croyla — Mumbai GTFS](https://github.com/croyla/mumbai-gtfs/raw/refs/heads/main/gtfs.zip) |
| Telangana GTFS | OpenCity Data Portal / Mobility Database reference in the project documentation |
| Andhra Pradesh GTFS | [Neo2308 — APSRTC GTFS](https://github.com/Neo2308/apsrtc-gtfs/raw/refs/heads/main/gtfs/gtfs.zip) |
| Pune GTFS | [Mobility Database feed record](https://mobilitydatabase.org/feeds/gtfs/mdb-3137) |

The project documentation also references a Lepton Software India transit-data product covering multiple Indian cities. Dataset coverage can vary by feed and by the version packaged with the repository.

### GTFS files

| File | Purpose |
|---|---|
| `agency.txt` | Transit agency details. |
| `calendar.txt` | Weekly service pattern and service date range. |
| `calendar_dates.txt` | Service exceptions, when available. |
| `routes.txt` | Route identifiers, names, and route types. |
| `trips.txt` | Trips associated with routes and service calendars. |
| `stop_times.txt` | Arrival/departure times and stop sequence for trips. |
| `stops.txt` | Stop names and geographical coordinates. |
| `shapes.txt` | Geographic points describing route shapes, when available. |
| `fare_attributes.txt` | Fare information, when available. |
| `fare_rules.txt` | Fare-to-route or zone rules, when available. |
| `feed_info.txt` | Feed publisher and version metadata, when available. |

Not every feed contains every optional GTFS table. The pipeline uses the files and fields available in the uploaded feed.

### Packaged data

The repository includes `DATA.zip`, which contains the consolidated dataset and supporting files:

| File | Description |
|---|---|
| `ROUTERANKER_MASTER_DATASET.csv` | Main consolidated route-level dataset. |
| `COLUMN_MAPPING.csv` | Column mapping and reference information. |
| `MASTER_DATASET_AUDIT_REPORT.txt` | Dataset inventory and audit notes. |
| `SUPPORT_hourly_activity.csv` | Scheduled stop events aggregated by source and hour. |
| `SUPPORT_route_stop_bridge.csv` | Route-to-stop relationship data. |
| `SUPPORT_shapes.csv` | GTFS shape-point support data. |
| `SUPPORT_stops.csv` | Stop-level details and coordinates. |
| `SUPPORT_trips_detail.csv` | Trip-level supporting data. |
| `SUPPORT_fares_detail.csv` | Fare-related supporting data. |

The packaged audit report records five source datasets (`andhrapradesh`, `delhi`, `mumbai`, `pune`, and `telangana`) and the following source-table inventory:

| Item | Recorded count |
|---|---:|
| Route records | 8,287 |
| Trips | 246,422 |
| Stop-time records | 7,997,381 |
| Stops | 34,482 |

These are counts recorded in the packaged dataset audit, not live transit-service totals.

## ⚙️ Feature Engineering

The route-level workflow uses available fields and engineered indicators such as:

| Feature | Description |
|---|---|
| `source_dataset` | Identifies the source transit feed. |
| `route_type` | GTFS route type. |
| `route_length_km` | Route length where geographical information is available. |
| `unique_stops` | Number of unique stops associated with a route. |
| `avg_stops_per_trip` | Average number of stops per trip. |
| `service_span_hours` | Estimated span of scheduled service. |
| `route_length_missing` | Indicator for missing route-length information. |
| `trip_count` | Target variable used by the supervised modelling workflow. |
| `hour` | Hour extracted from scheduled arrival time. |
| `hourly_activity` | Scheduled stop-event counts grouped by hour. |

The preprocessing workflow handles missing numeric and categorical values, scales numeric features, and encodes categorical features as required by the model pipeline. Feature availability may vary by source feed.

## 🧠 Machine Learning and Analytical Methods

1. **K-Means Clustering** — Groups routes using selected operational features to explore similarities between routes.
2. **DBSCAN** — Performs density-based clustering, including geographical stop clustering using stop coordinates.
3. **Regression** — Predicts route-related trip counts. Implemented candidates include Random Forest Regressor, Extra Trees Regressor, and XGBoost Regressor when XGBoost is available.
4. **Classification** — Creates activity bands (Low, Medium, High) from trip-count values and evaluates models such as Random Forest Classifier and XGBoost Classifier when available.
5. **Route Merge Candidate Analysis** — Compares route stop sets and identifies pairs that meet shared-stop similarity criteria. These are candidates for review, not automatic merge instructions.
6. **Route Split Candidate Analysis** — Flags routes in the upper range of route length and unique-stop counts for possible split review.
7. **Trip-Frequency Scenario Analysis** — Compares scheduled trip counts with model predictions, assigns review actions and priorities, and calculates a capped scenario.
8. **SHAP Explainability** — Provides feature-contribution analysis for supported trained models when SHAP is installed and the selected model supports the workflow.

## 📈 Model Evaluation and Interpretation

The dashboard displays evaluation results produced by the current training run. Metrics may include:

- **Regression:** MAE, RMSE, and R².
- **Classification:** Accuracy, precision, recall, F1-score, and confusion matrix.
- **Clustering:** Cluster assignments and silhouette-related analysis, where implemented.
- **Optimization scenarios:** Baseline-versus-simulated comparisons and candidate counts.

Keep the following concepts separate:

1. **Model performance** measures how well a model performs on its evaluation data.
2. **Optimization impact** measures the difference between a baseline and a simulated scenario.
3. **Candidate count** indicates how many routes or route pairs were flagged for review; it does not mean those routes should automatically be removed or merged.

> Do not interpret R² as classification accuracy or a simulated trip change as model accuracy. Scenario estimates are not guaranteed operational savings. Real service changes require validation using passenger counts, GPS/AVL records, service reliability, vehicle capacity, and feedback from transit operators.

## 🖥️ Technology Stack

| Component | Technologies |
|---|---|
| Programming language | Python |
| Dashboard / frontend | Streamlit |
| Data processing | Pandas, NumPy |
| Machine learning | scikit-learn, XGBoost |
| Scientific computing | SciPy |
| Visualization | Plotly |
| Geospatial visualization | Folium and GTFS geographic fields |
| Model explainability | SHAP |
| Model persistence / utilities | Joblib |

Dependencies are listed in [`requirements.txt`](requirements.txt).

## 📁 Repository Structure

```text
RouteRanker/
│
├── app.py
│   └── Main Streamlit application
│
├── backend/
│   ├── pipeline_engine.py
│   │   └── Data loading, preprocessing, modelling,
│   │       inference, clustering and candidate generation
│   ├── architect.png
│   │   └── System architecture diagram
│   ├── NOTEBOOKS/
│   │   └── Development and analysis notebooks
│   ├── others/
│   │   ├── DATA/
│   │   ├── datasets/
│   │   ├── new datamaster/
│   │   └── week6csvextractfor/
│   │       └── Supporting datasets and exported results
│   └── reports/
│       └── EDA and feature-engineering reports
│
├── .streamlit/
│   └── config.toml
│
├── DATA.zip
├── routeranker_logo_v3.png
├── icon_r.ico
├── requirements.txt
├── LICENSE
├── .gitignore
└── README.md
```

The repository may also include project documentation in PDF format and additional files within nested data and report folders.

## 🚀 Installation and Setup

### Prerequisites

- Python 3.10 or later
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/springboardmentor802-dotcom/RouteRanker-AI-Powered-Public-Transit-Route-Optimization.git
cd RouteRanker-AI-Powered-Public-Transit-Route-Optimization
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run the application

From the project root directory:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, usually:

```text
http://localhost:8501
```

## Using the Application

1. Launch RouteRanker using `streamlit run app.py`.
2. Use the sign-in screen presented by the application.
3. Upload a supported GTFS ZIP package or CSV data package.
4. Review the detected file inventory and confirm that the data loaded successfully.
5. Configure the pipeline:
   - Enable or disable 5-fold cross-validation.
   - Select inference on the unseen holdout set (20%) or the full dataset.
   - Set the over/underutilization threshold.
   - Set the maximum capped scenario adjustment.
6. Select **Train Models & Launch Dashboard**.
7. Explore the dashboard sections from the sidebar.
8. Review tables, charts, map views, model metrics, and downloadable outputs.

A local preprocessed-data loading option is also available when the expected master dataset and supporting files are present in the configured project folder.

## ⚙️ Configuration

The Streamlit theme is configured in `.streamlit/config.toml`. The supplied configuration uses a dark theme with a crimson accent and sets the Streamlit upload limit to **500 MB**.

The effective upload and processing limits may also depend on the hosting platform and available memory.

## ⚠️ Limitations and Responsible Use

- GTFS scheduled data does not directly measure passenger demand, occupancy, or actual congestion.
- A model-flagged route should be investigated; it should not automatically be labelled inefficient.
- Shared stops alone do not prove that two routes should be merged.
- Long-route candidates require geographical, service, and operator review before any split.
- Missing, inconsistent, or outdated feed information can affect feature generation and predictions.
- Route and stop identifiers can repeat between feeds; source-feed identifiers should be retained when combining records.
- Model metrics depend on the selected data, training run, and validation configuration.
- Simulated frequency adjustments are scenario estimates, not guaranteed reductions in cost, vehicles, trips, or travel time.
- Real deployment should be validated using passenger counts, GPS/AVL records, service reliability, vehicle capacity, and transit-operator feedback.

## ⚠️ Important Notes

## Future Scope


- Integrate passenger-count and vehicle-occupancy data.
- Include real-time GPS / Automatic Vehicle Location (AVL) feeds.
- Improve route-performance models using observed operational outcomes.
- Add stronger temporal and peak-hour analysis.
- Validate merge, split, and frequency suggestions with transit agencies.
- Expand the system to additional cities and transit networks.
- Add deployment monitoring and periodic model retraining.

## 📄 License

See the [`LICENSE`](LICENSE) file for the licensing terms of this project.

---

<div align="center">

**RouteRanker — Understand routes. Analyze patterns. Explore better transit networks.**

</div>
