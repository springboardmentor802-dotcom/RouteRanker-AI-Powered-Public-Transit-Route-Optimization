# RouteRanker – AI-Powered Public Transit Route Optimization
> **Infosys Springboard Project | Milestones 1, 2, 3 & 4 (Week 7) Complete Deliverables**

RouteRanker is an AI-powered public transit route optimization platform designed to evaluate, rank, and optimize urban bus transit networks using General Transit Feed Specification (GTFS) data.

---

## Progress Overview

- [x] **Week 1: Data Ingestion, Profiling & Relational Architecture**
  - Ingested authentic Hyderabad TGSRTC GTFS feed (1,031 routes, 44,892 trips, 5,028 stops, 1,132,807 stop-times).
  - Data quality audits: confirmed 0 duplicate rows and 0 missing values in core operational fields.
  - Relational integrity verification: 100% passed across all primary-foreign key relationships.
  - Initial 5 exploratory charts in `outputs/visualizations/`.

- [x] **Week 2: Transit Network Modeling & Schedule Analytics**
  - Continuous schedule timestamp parsing and trip duration calculation.
  - Geodesic distance (Haversine formula) and scheduled commercial operating speed ($km/h$) profiling.
  - Headway computation (32,077 consecutive departure intervals) contrasting Morning Peak, Evening Peak, and Off-Peak.
  - Directed transit network graph modeling with **NetworkX** (5,028 nodes, 12,155 directed edges).
  - Quantitative hub identification using **Degree Centrality**, **PageRank**, and **Betweenness Centrality** (identifying Secunderabad, Lingampally, Afzalgunj, CBS, Koti, Tarnaka).
  - 5 advanced analytical visualizations (Charts 06–10 in `outputs/visualizations/`).

- [x] **Week 3: Exploratory Data Analysis (EDA) & Corridor Overlap**
  - Analyzed diurnal service activity windows across 24 hours: established Morning Peak (07:00–10:59, 10,391 trips) and Evening Peak (16:00–19:59, 11,131 trips).
  - Identified top trunk routes (Route 219, Route 300, Route 10H) vs. low-frequency feeder services.
  - Generated spatial stop-density heatmap, route-stop distribution heatmap, and route 24-hour service heatmaps.
  - Formulated pairwise Jaccard similarity indices to detect overlapping routes across 89,724 route pairs (19,402 high-overlap corridors).
  - Filtered 245 candidate underutilized routes with low scheduled service provision.
  - Created 12 publication-quality visualizations in `outputs/eda/visualizations/`.

- [x] **Week 4: Data Preprocessing, Feature Engineering & ML Preparation**
  - Executed end-to-end GTFS data cleaning, bounding box validation, and referential integrity enforcement.
  - Engineered 17 route-level operational, temporal, and spatial features with categorical encoding.
  - Prepared ML-ready clustering (`clustering_dataset.csv`) and classification (`classification_dataset.csv`) datasets.
  - Implemented leak-free 80:20 train-validation splitting with stratified sampling on service tiers.
  - Fitted and serialized `StandardScaler` and `MinMaxScaler` exclusively on training data.

- [x] **Week 5: Machine Learning Model Selection & Training**
  - Unsupervised clustering: Trained **K-Means** ($K=3$, Silhouette: 0.5739, Davies-Bouldin: 0.8205) establishing High-Utilization (Trunk), Moderate-Utilization (Radial), and Low-Utilization (Feeder) archetypes.
  - Trained **DBSCAN** density clustering ($\varepsilon=1.35$, MinPts=5), uncovering core dense corridors and isolating 46 anomalous outlier routes (5.58%).
  - Supervised classification: Formulated transparent proxy categories (**Balanced**, **Overcrowded**, and **Underutilized**).
  - Trained and benchmarked **Random Forest** and **XGBoost** classifiers on leak-free validation sets.
  - Extracted feature importances, demonstrating that `total_trips`, `scheduled_service_frequency`, and peak rush departures drive performance classification.
  - Saved trained models to `models/` (`kmeans_model.joblib`, `dbscan_model.joblib`, `random_forest_model.joblib`, `xgboost_model.joblib`).

- [x] **Week 6: Model Inference, Route Optimization & Impact Simulation**
  - Executed whole-fleet inference across all 1,031 transit routes, computing posterior class probabilities and prediction confidence (`outputs/inference/route_predictions.csv`).
  - Developed a rule-based Route Optimization Recommendation Engine generating 602 actionable proposals across 4 strategies: **Merging**, **Splitting**, **Frequency Increase**, and **Service Review / Reduction** (`outputs/optimization/route_optimization_suggestions.csv`).
  - Conducted a Before vs. After operational impact simulation (`outputs/optimization/before_after_comparison.csv`), projecting a **21.8% reduction in peak commuter headway**, an **11.8% overall network headway improvement**, and a **15.0% reduction in average trip duration**.
  - Generated 9 high-resolution model visualizations in `outputs/models/visualizations/`.

- [x] **Week 7: React-Based Dashboard Development & FastAPI Backend**
  - Built production **React.js + Vite** single-page web dashboard with **Tailwind CSS**, **Recharts**, and **Lucide React icons**.
  - Implemented 7 full-featured views: **Overview**, **GTFS Upload**, **Route Clustering**, **Model Predictions**, **Route Optimization**, **Scenario Comparison**, and **Reports & Downloads**.
  - Developed asynchronous **FastAPI backend** in Python with RESTful endpoints for KPIs, predictions, clustering, optimization suggestions, GTFS validation, and CSV export.
  - Interactive Live Prediction Sandbox for real-time model evaluation with custom transit inputs.
  - Integrated single-command production deployment: `python run_backend.py` serves both the backend API and compiled React dashboard on `http://127.0.0.1:8000`.
  - Captured actual full-page dashboard screenshots in `docs/screenshots/` and compiled `docs/WEEK_7_TECHNICAL_DOCUMENTATION.md` and `docs/STAKEHOLDER_PRESENTATION.md`.

---

## Dataset: Hyderabad TGSRTC Bus GTFS
- **Agency:** Telangana State Road Transport Corporation (TGSRTC)
- **Source:** Open Data Telangana (`telangana_opendata_gtfs_tgsrtc_08_february_2026.zip`)
- **Coverage:** Greater Hyderabad Metropolitan Area
- **Validity:** Feed valid across all 7 days of the week (`MTWTFSS`)

### Verified Table Scale
| GTFS Table | Records (Rows) | Attributes (Cols) | Duplicate Rows | Missing Values (%) | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `routes.txt` | **1,031** | 4 | 0 | 0.00% | Distinct bus routes operated across Hyderabad |
| `trips.txt` | **44,892** | 5 | 0 | 0.00% | Individual scheduled bus journeys across routes |
| `stop_times.txt`| **1,132,807** | 6 | 0 | 0.00% | Scheduled arrivals & departures for every stop event |
| `stops.txt` | **5,028** | 6 | 0 | 0.00% | Physical bus stops with latitude & longitude |
| `calendar.txt` | **1** | 10 | 0 | 0.00% | Weekly operating calendar (Mon-Sun active) |
| `agency.txt` | **1** | 5 | 0 | 0.00% | Agency information (TGSRTC, Asia/Kolkata) |
| `feed_info.txt` | **1** | 8 | 0 | 0.00% | Open Data Telangana metadata |

---

## Transit Graph Network Properties (NetworkX)

- **Total Nodes ($|V|$):** 5,028 bus stops
- **Total Directed Edges ($|E|$):** 12,155 directed transit legs
- **Graph Density:** 0.000481 (sparse urban transit topology)
- **Weakly Connected Components:** 1 (100% contiguous network coverage)
- **Largest Strongly Connected Component:** 4,874 stops (96.94% reciprocal connectivity)
- **Top Transfer Interchanges:** Secunderabad (degree 62), Lingampally (degree 56), Patancheruvu (degree 36), Afzalgunj (degree 36), JBS (degree 32), CBS (degree 30), Koti (degree 28).

---

## Project Structure

```text
RouteRanker – AI-Powered Public Transit Route Optimization/
├── data/
│   ├── raw/                                # Raw GTFS text files (Week 1)
│   │   ├── agency.txt
│   │   ├── calendar.txt
│   │   ├── feed_info.txt
│   │   ├── routes.txt
│   │   ├── stop_times.txt
│   │   ├── stops.txt
│   │   └── trips.txt
│   └── processed/                          # Cleaned and ML-ready datasets (Week 4)
│       ├── cleaned_routes.csv
│       ├── cleaned_stops.csv
│       ├── cleaned_trips.csv
│       ├── cleaned_stop_times.csv
│       ├── clustering_dataset.csv          (1,031 routes x 14 attributes)
│       ├── classification_dataset.csv      (1,031 routes x 16 attributes)
│       ├── train_clustering.csv / train_clustering_scaled.csv (80% train partition)
│       ├── validation_clustering.csv / validation_clustering_scaled.csv (20% val partition)
│       ├── train_classification.csv / train_classification_scaled.csv (Stratified train)
│       ├── validation_classification.csv / validation_classification_scaled.csv (Stratified val)
│       ├── feature_metadata.json           (Feature column metadata and scaling parameters)
│       └── scalers/
│           ├── standard_scaler.joblib      (Fitted StandardScaler on training data)
│           └── minmax_scaler.joblib        (Fitted MinMaxScaler on training data)
├── backend/                                # FastAPI Backend API (Week 7)
│   ├── app.py                              # Main FastAPI app, routes & static mounting
│   └── services/                           # Backend services
│       ├── data_service.py                 # Transit KPIs, predictions & recommendations
│       ├── ml_service.py                   # Model inference & feature importances
│       └── gtfs_service.py                 # Multi-file GTFS upload & validation
├── docs/                                   # Technical Documentation & Deliverables
│   ├── WEEK_7_TECHNICAL_DOCUMENTATION.md   # Week 7 Full Architectural & API Reference
│   ├── STAKEHOLDER_PRESENTATION.md         # Stakeholder slide deck with actual screenshots
│   └── screenshots/                        # Actual live dashboard views (1440x900)
│       ├── 01_overview_dashboard.png
│       ├── 02_gtfs_upload.png
│       ├── 03_route_clustering.png
│       ├── 04_model_predictions.png
│       ├── 05_route_optimization.png
│       ├── 06_scenario_comparison.png
│       └── 07_reports_and_downloads.png
├── frontend/                               # React.js + Vite Single Page Application (Week 7)
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js                      # Vite config with Tailwind & proxy
│   ├── dist/                               # Production compiled web assets
│   └── src/
│       ├── api/client.js                   # Axios client
│       ├── components/                     # Sidebar, Navbar, KPICard, LoadingSpinner
│       ├── pages/                          # 7 Dashboard Views (Overview, Upload, etc.)
│       ├── App.jsx                         # Main Router
│       ├── index.css                       # Tailwind CSS styling
│       └── main.jsx                        # React root entrypoint
├── models/                                 # Serialized Machine Learning Models (Week 5)
│   ├── kmeans_model.joblib                 (Fitted K-Means K=3 clusterer)
│   ├── dbscan_model.joblib                 (Fitted DBSCAN density clusterer)
│   ├── random_forest_model.joblib          (Fitted Random Forest classifier)
│   └── xgboost_model.joblib                (Fitted XGBoost multi-class classifier)
├── notebooks/
│   ├── 01_week1_gtfs_exploration.ipynb     # Week 1 Interactive notebook
│   ├── 02_week2_network_modeling.ipynb     # Week 2 Interactive graph modeling notebook
│   ├── 03_exploratory_data_analysis.ipynb  # Week 3-4 EDA & Preprocessing Walkthrough
│   └── 04_model_training_and_optimization.ipynb # Week 5-6 ML, Inference & Optimization
├── outputs/
│   ├── inspection_summary.csv / json       # Week 1 data profiling table & schema
│   ├── route_performance_metrics.csv       # Week 2 speeds, headways & durations
│   ├── stop_centrality_metrics.csv         # Week 2 stop degree, betweenness & PageRank
│   ├── week2_network_summary.json          # Week 2 graph topology parameters
│   ├── eda/                                # Week 3 EDA deliverables & 12 visualizations
│   │   ├── peak_hour_analysis.csv
│   │   ├── route_frequency_analysis.csv
│   │   ├── route_overlap_analysis.csv
│   │   ├── underutilized_route_candidates.csv
│   │   └── visualizations/                 (12 High-Resolution 300 DPI PNGs)
│   ├── models/                             # Week 5 Evaluation metrics & reports
│   │   ├── clustering_evaluation_metrics.json
│   │   ├── classification_evaluation_metrics.json
│   │   └── visualizations/                 (9 High-Resolution 300 DPI PNGs)
│   ├── inference/                          # Week 6 Model predictions
│   │   └── route_predictions.csv
│   └── optimization/                       # Week 6 Operational recommendations
│       ├── route_optimization_suggestions.csv
│       └── before_after_comparison.csv
├── run_backend.py                          # Single-command runner for FastAPI & React dashboard
└── src/
    ├── __init__.py
    ├── data_loader.py                      # GTFS typed loader
    ├── inspector.py                        # Profiling & relational audits
    ├── visualizer.py                       # Week 1 visualization module
    ├── run_inspection.py                   # Week 1 runner
    ├── schedule_analyzer.py                # Week 2 headway, speed & duration analytics
    ├── network_graph.py                    # Week 2 NetworkX transit graph module
    ├── week2_visualizer.py                 # Week 2 visualization module
    ├── run_week2_analysis.py               # Week 2 runner
    ├── eda.py                             # Week 3 Diurnal windows & hourly analysis
    ├── route_analysis.py                   # Week 3 Route frequency & underutilization
    ├── route_overlap.py                    # Week 3 Pairwise Jaccard stop overlap
    ├── data_preprocessing.py              # Week 4 GTFS data cleaning & integrity
    ├── feature_engineering.py             # Week 4 Route-level feature construction
    ├── dataset_preparation.py             # Week 4 Scaling & train/val split
    ├── clustering_models.py                # Week 5 K-Means & DBSCAN algorithms
    ├── classification_models.py            # Week 5 Random Forest & XGBoost classifiers
    ├── model_inference.py                  # Week 6 Whole-fleet inference engine
    ├── route_optimization.py               # Week 6 Multi-criteria recommendation engine
    ├── before_after_comparison.py          # Week 6 Before vs. after impact simulation
    ├── run_milestone2_pipeline.py          # Master Milestone 2 runner
    └── run_milestone3_pipeline.py          # Master Milestone 3 runner
```

---

## How to Run the React Dashboard & FastAPI Backend

### 1. Launch the Integrated Application (FastAPI + React Dashboard)
Run the unified backend server from the project root:
```powershell
python run_backend.py
```
- Open your browser to **`http://127.0.0.1:8000`** to access the complete interactive React analytics dashboard.
- Access the interactive OpenAPI / Swagger API docs at **`http://127.0.0.1:8000/docs`**.

### 2. Full-Stack Development Mode (With Hot Reloading)
If you wish to make live modifications to the React code with instant Hot Module Replacement:
- **Terminal 1 (Backend API):**
  ```powershell
  python run_backend.py
  ```
- **Terminal 2 (Frontend Dev Server):**
  ```powershell
  cd frontend
  npm run dev
  ```
- Access the Vite development server at **`http://localhost:5173`**.

---

## How to Execute Prior Milestones (Batch Pipelines)

### 1. Prerequisites
Ensure Python 3.10+ is installed with required packages:
```bash
pip install pandas numpy matplotlib seaborn networkx scipy scikit-learn joblib xgboost
```

### 2. Run Week 1 Ingestion & Profiling
```bash
python src/run_inspection.py
```

### 3. Run Week 2 Network Graph Modeling & Schedule Analytics
```bash
python src/run_week2_analysis.py
```

### 4. Run Milestone 2 (Week 3 & Week 4) Pipeline
Execute the end-to-end Milestone 2 EDA and data preprocessing pipeline:
```bash
python -m src.run_milestone2_pipeline
```

### 5. Run Milestone 3 (Week 5 & Week 6) Pipeline
Execute the complete machine learning training, inference, and optimization pipeline:
```bash
python -m src.run_milestone3_pipeline
```

### 6. Interactive Jupyter Notebooks
Launch in VS Code or Jupyter Notebook:
- `notebooks/01_week1_gtfs_exploration.ipynb` (Week 1 Data Ingestion & Relational Inspection)
- `notebooks/02_week2_network_modeling.ipynb` (Week 2 Network Topology & Centrality Analytics)
- `notebooks/03_exploratory_data_analysis.ipynb` (Milestone 2 EDA, Overlap & Data Preparation)
- `notebooks/04_model_training_and_optimization.ipynb` (Milestone 3 Machine Learning, Inference & Optimization)
