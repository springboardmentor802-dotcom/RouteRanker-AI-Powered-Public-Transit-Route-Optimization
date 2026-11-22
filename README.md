::: {align="center"}
# RouteRanker

### AI-Powered Public Transit Route Optimization

**Analyze public-transit networks. Discover route patterns. Explore
data-driven optimization opportunities.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Machine
Learning](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Status](https://img.shields.io/badge/Project-Academic%20%2F%20Prototype-6A5ACD)]()
:::

------------------------------------------------------------------------

## 📌 Project Overview

**RouteRanker** is a data-driven public transit analysis and
route-optimization prototype. It works with General Transit Feed
Specification (**GTFS**) data to examine routes, trips, stops, stop
times, operating calendars, and geographical information across multiple
Indian transit datasets.

The project combines data processing, feature engineering, exploratory
analysis, machine-learning workflows, route comparison, and an
interactive **Streamlit dashboard**. Its purpose is to help users
investigate scheduled service patterns and identify route pairs or
services that may deserve further operational review.

The dashboard brings together route-level indicators, clustering, model
outputs, and candidate optimization scenarios in one interface.

> **Important:** RouteRanker currently analyzes GTFS schedule and
> network data. Unless passenger-count or observed operational data is
> separately supplied, scheduled trips and stop events must not be
> interpreted as actual passenger demand, occupancy, congestion, or
> measured real-world efficiency. Recommendations are decision-support
> candidates, not automatic instructions to change public services.

## 🎯 Project Objectives

-   Analyze public-transit routes, trips, stops, and scheduled service
    patterns.
-   Build route-level features from GTFS source tables.
-   Explore overutilized and underutilized route indicators using
    available schedule-derived features.
-   Group routes with similar operational characteristics using
    clustering techniques.
-   Examine routes with shared stops and identify possible merge-review
    candidates.
-   Identify long-route candidates for further split analysis.
-   Train and evaluate machine-learning models for route-related
    predictions.
-   Present results, comparisons, and visual insights through a
    Streamlit dashboard.
-   Help planners investigate optimization opportunities using
    transparent, reviewable indicators.

## ✨ Main Application Areas

The current application code and repository layout indicate the
following areas:

  -----------------------------------------------------------------------
  Area                                What it is used for
  ----------------------------------- -----------------------------------
  Data upload and pipeline            Load a GTFS data package and
                                      prepare the data for analysis

  Route overview                      Explore route-level information and
                                      operational indicators

  Overutilized / underutilized        Review routes using the indicators
  analysis                            available in the processed dataset

  K-Means clustering                  Group routes by selected
                                      operational features

  DBSCAN clustering                   Explore density-based and
                                      geographical stop clusters

  Shared-stop merge candidates        Find route pairs with shared-stop
                                      patterns for further review

  Long-route split candidates         Flag long routes for additional
                                      split analysis

  Regression models                   Display regression model training
                                      and evaluation outputs

  Classification models               Display classification model
                                      outputs

  Workflow and explainability         Present the analysis workflow and
                                      feature-importance / SHAP-related
                                      insights where available

  Interactive visualizations          Explore charts, tables, and
                                      downloadable results
  -----------------------------------------------------------------------

The exact output of each analysis depends on the uploaded data, feature
availability, and successful execution of the backend pipeline.

## 🧠 Machine Learning and Analysis

The application imports and uses the following analysis components from
the backend pipeline:

-   **K-Means:** operational grouping of routes using selected route
    features.
-   **DBSCAN:** density-based clustering, including geographical
    stop-clustering functionality.
-   **Regression models:** route-related prediction and evaluation
    workflow.
-   **Classification models:** route-related category prediction
    workflow.
-   **SHAP feature importance:** model explanation / feature
    contribution analysis where supported by the trained model.
-   **Merge-candidate analysis:** shared-stop route-pair analysis.
-   **Split-candidate analysis:** identification of long-route
    candidates for review.

The backend pipeline exposes functions for loading uploaded data,
running inference, training milestone models, computing clustering
results, and building merge / split candidates.

**Model performance should be reported using the metrics produced by the
current run.** Do not treat a regression score such as R² as
classification accuracy, and do not describe a trip-reduction estimate
as model accuracy. A simulated optimization result is not proof that the
same reduction can be achieved in real-world operations.

## 🔄 Project Workflow

``` text
GTFS Data Package
       │
       ▼
Data Loading and Validation
       │
       ▼
Data Cleaning / Preprocessing
       │
       ▼
Feature Engineering
       │
       ▼
Exploratory Data Analysis (EDA)
       │
       ▼
Route Profiles and Operational Features
       │
       ▼
Machine-Learning Workflows
(K-Means • DBSCAN • Regression • Classification)
       │
       ▼
Route Review and Candidate Generation
(Shared Stops • Merge Review • Long-Route Split Review)
       │
       ▼
Evaluation, Explainability and Comparison
       │
       ▼
Streamlit Dashboard
       │
       ▼
Human Review and Planning Decisions
```

## 🗺️ Dataset and Data Sources

The project uses GTFS-based public-transit information from five source
datasets:

-   Andhra Pradesh
-   Delhi
-   Mumbai
-   Pune
-   Telangana

The earlier project documentation records the following source
references:

  ---------------------------------------------------------------------------------------------------------------------
  Dataset                             Source reference
  ----------------------------------- ---------------------------------------------------------------------------------
  Delhi Bus GTFS                      [Ethan C. --- Delhi GTFS](https://ethanc8.github.io/delhi-gtfs/bus.zip)

  Mumbai GTFS                         [Croyla --- Mumbai
                                      GTFS](https://github.com/croyla/mumbai-gtfs/raw/refs/heads/main/gtfs.zip)

  Telangana GTFS                      OpenCity Data Portal / Mobility Database reference in the project documentation

  Andhra Pradesh GTFS                 [Neo2308 --- APSRTC
                                      GTFS](https://github.com/Neo2308/apsrtc-gtfs/raw/refs/heads/main/gtfs/gtfs.zip)

  Pune GTFS                           [Mobility Database feed record](https://mobilitydatabase.org/feeds/gtfs/mdb-3137)
  ---------------------------------------------------------------------------------------------------------------------

The project summary document also references a Lepton Software India
transit-data product covering multiple Indian cities. Dataset coverage
can vary by feed and by the version packaged with the repository.

### GTFS files and concepts

  -----------------------------------------------------------------------
  GTFS file                           Purpose
  ----------------------------------- -----------------------------------
  `agency.txt`                        Transit agency details

  `calendar.txt`                      Weekly service pattern and service
                                      date range

  `fare_attributes.txt`               Fare information

  `fare_rules.txt`                    Fare-to-route / zone rules

  `feed_info.txt`                     Feed publisher and version metadata

  `routes.txt`                        Route identifiers, names, and route
                                      types

  `shapes.txt`                        Geographic points describing route
                                      shapes

  `stop_times.txt`                    Arrival / departure times and stop
                                      sequence for trips

  `stops.txt`                         Stop names and geographical
                                      coordinates

  `trips.txt`                         Trips associated with routes and
                                      service calendars
  -----------------------------------------------------------------------

### Packaged data

The repository includes `DATA.zip`. The supplied archive contains the
following files:

  -----------------------------------------------------------------------
  File                                Description
  ----------------------------------- -----------------------------------
  `ROUTERANKER_MASTER_DATASET.csv`    Main consolidated route-level
                                      dataset

  `COLUMN_MAPPING.csv`                Column mapping / reference
                                      information

  `MASTER_DATASET_AUDIT_REPORT.txt`   Dataset inventory and audit notes

  `SUPPORT_hourly_activity.csv`       Scheduled stop events aggregated by
                                      source and hour

  `SUPPORT_route_stop_bridge.csv`     Route-to-stop relationship support
                                      table

  `SUPPORT_shapes.csv`                GTFS shape-point support data

  `SUPPORT_stops.csv`                 Stop-level support data

  `SUPPORT_trips_detail.csv`          Trip-level support data

  `SUPPORT_fares_detail.csv`          Fare detail support data
  -----------------------------------------------------------------------

The audit report describes five source datasets (`andhrapradesh`,
`delhi`, `mumbai`, `pune`, and `telangana`) and records **8,287 route
records**, **246,422 trips**, **7,997,381 stop-time records**, and
**34,482 stops** in the relevant source tables. These are dataset
inventory figures, not live service counts.

## 📊 Feature Engineering and Analysis

The earlier analysis documentation describes the following engineered
information:

  -----------------------------------------------------------------------
  Feature / dataset                   Description
  ----------------------------------- -----------------------------------
  `hour`                              Hour extracted from scheduled
                                      arrival time

  `hourly_activity`                   Scheduled stop-event counts by hour

  `trip_frequency`                    Number of trips associated with a
                                      route

  `stops_per_trip`                    Number of stops associated with a
                                      trip

  `route_profile`                     Route information combined with
                                      trip-count and stop-count features

  `route_features`                    Extended route-level features,
                                      including available service, stop,
                                      and geographic indicators
  -----------------------------------------------------------------------

The packaged audit report lists `route_features` with fields such as
`trip_count`, `avg_stops_per_trip`, `service_span_hours`,
`unique_stops`, latitude / longitude coverage, and `route_length_km`.
Availability varies by source feed; missing values should be considered
during analysis.

## 📈 Evaluation and Interpretation

Use the metrics shown by the application for the specific model and run
being discussed.

Typical evaluation concepts include:

-   **Regression:** MAE, RMSE, and R², where provided by the training
    workflow.
-   **Classification:** accuracy and other classification metrics, where
    provided by the training workflow.
-   **Clustering:** cluster assignments and cluster-quality measures,
    where implemented and displayed.
-   **Optimization scenarios:** before-versus-simulated comparisons and
    candidate counts, where produced by the pipeline.

Keep these concepts separate:

1.  **Model performance** measures how well a model performs on its
    evaluation data.
2.  **Optimization impact** measures the difference between a baseline
    and a simulated scenario.
3.  **Candidate count** indicates how many routes or route pairs were
    flagged for review; it does not mean those routes should
    automatically be removed or merged.

## 🖥️ Technology Stack

  Component                          Technologies
  ---------------------------------- -----------------------------------
  Programming language               Python
  Dashboard / frontend               Streamlit
  Data processing                    Pandas, NumPy
  Machine learning                   scikit-learn, XGBoost
  Scientific computing               SciPy
  Visualization                      Plotly
  Model explainability               SHAP
  Model persistence                  Joblib
  Geospatial / map-related support   Folium and GTFS geographic fields

The dependency list is maintained in
[`requirements.txt`](requirements.txt).

## 📁 Repository Structure

The following structure is based on the current GitHub repository
screenshots and the supplied project files. Some folders contain
additional notebooks, reports, or supporting files.

``` text
RouteRanker-AI-Powered-Public-Transit-Route-Optimization/
│
├── .streamlit/
│   └── config.toml
│       # Streamlit theme and server configuration
│
├── backend/
│   ├── NOTEBOOKS/
│   │   └── ...
│   │       # Development and analysis notebooks
│   │
│   ├── others/
│   │   └── ...
│   │       # Supporting project resources
│   │
│   ├── reports/
│   │   └── ...
│   │       # Analysis and generated reports
│   │
│   ├── architect.png
│   │   # Project architecture diagram
│   │
│   └── pipeline_engine.py
│       # Core data, ML, inference and optimization pipeline
│
├── .gitignore
│   # Files and folders excluded from Git tracking
│
├── AI_RouteRanker – AI-Powered Public Transit
│   └── Route Optimization.pdf
│       # Project documentation
│
├── DATA.zip
│   # Main dataset and supporting CSV / audit files
│
├── LICENSE
│   # Repository license
│
├── app.py
│   # Main Streamlit application
│
├── icon_r.ico
│   # Application icon
│
├── requirements.txt
│   # Python dependencies
│
└── README.md
    # Project documentation
```

> The contents inside `NOTEBOOKS/`, `others/`, and `reports/` are
> abbreviated here to keep the tree readable. The tree reflects the
> folders and files visible in the supplied repository screenshots; it
> is not an exhaustive listing of every nested file.

## ⚙️ Installation and Setup

### 1. Clone the repository

``` bash
git clone "https://github.com/springboardmentor802-dotcom/RouteRanker-AI-Powered-Public-Transit-Route-Optimization.git"
cd RouteRanker-AI-Powered-Public-Transit-Route-Optimization
```

### 2. Create a virtual environment

**Windows (PowerShell):**

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

``` bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Check the project files

Make sure the repository contains:

-   `app.py`
-   `backend/pipeline_engine.py`
-   `requirements.txt`
-   `DATA.zip` (if you intend to use the packaged dataset)
-   `.streamlit/config.toml`

### 5. Run the Streamlit application

From the project root directory:

``` bash
streamlit run app.py
```

Streamlit will display a local URL in the terminal, usually:

``` text
http://localhost:8501
```

Open that address in your browser.

### 6. Use the dashboard

1.  Start the application.
2.  Sign in or create an account if the login screen is enabled in the
    current application version.
3.  Open the data-upload / pipeline section.
4.  Upload the data package in the format accepted by the application.
5.  Run the pipeline using the available settings.
6.  Explore route analysis, clustering, merge / split candidates, model
    outputs, and visualizations.
7.  Review the results before treating any candidate as an operational
    recommendation.

## 🎨 Streamlit Theme

The repository's `.streamlit/config.toml` configures a dark interface
with a crimson accent:

``` toml
[theme]
base = "dark"
primaryColor = "#DC143C"
backgroundColor = "#0B0B0D"
secondaryBackgroundColor = "#16161B"
textColor = "#FFFFFF"
font = "sans serif"

[server]
maxUploadSize = 500
```

The configured upload limit is **500 MB**. Actual upload and processing
limits may also depend on the deployment environment.

## ⚠️ Important Notes and Limitations

-   GTFS primarily describes scheduled public-transit service; it does
    not by itself provide passenger counts or actual vehicle occupancy.
-   A route flagged as underutilized by schedule-derived indicators is a
    route for investigation, not proof of low passenger demand.
-   Shared stops do not automatically mean two routes are duplicates.
    Direction, stop order, timetable, geography, and route purpose
    matter.
-   A long route is only a split candidate for review; a split may not
    be operationally suitable.
-   Missing or inconsistent GTFS fields can affect feature generation
    and model outputs.
-   Stop and route identifiers may repeat across different feeds. Keep
    `source_dataset` as part of joins and grouping keys where
    applicable.
-   Calendar and time fields should be validated before drawing
    service-day or peak-hour conclusions.
-   Model metrics and optimization estimates must be taken from the
    current run, not assumed from an earlier experiment.
-   Human review and local transit-planning knowledge are required
    before implementing any service change.

### Local icon path note

The supplied `app.py` snapshot contains a machine-specific absolute path
for `icon_r.ico`. If the application fails to start on another computer
because the icon cannot be found, update the icon path to a
project-relative path, for example:

``` python
from pathlib import Path
from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent
_ICON_PATH = PROJECT_DIR / "icon_r.ico"
_PAGE_ICON = Image.open(_ICON_PATH)
```

This makes the icon lookup independent of the original developer's
computer.

------------------------------------------------------------------------

::: {align="center"}
**RouteRanker --- Understand routes. Analyze patterns. Explore better
transit networks.**
:::
