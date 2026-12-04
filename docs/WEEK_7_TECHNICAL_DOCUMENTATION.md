# RouteRanker: Week 7 Technical Documentation
## React-Based Transit Dashboard & FastAPI Backend Architecture

**Project:** RouteRanker – AI-Powered Public Transit Route Optimization  
**Intern / Student:** Pranay  
**Internship Program:** Infosys Springboard  
**Dataset:** Hyderabad TGSRTC General Transit Feed Specification (GTFS)  
**Deliverable Scope:** Week 7 (React Frontend & FastAPI Backend Integration)  

---

## 1. System Overview

RouteRanker Week 7 transitions the machine learning and analytical pipelines developed in Milestones 1, 2, and 3 into a modern, full-stack decision-support system. The platform couples an asynchronous **FastAPI backend** in Python with a responsive **React.js + Vite** single-page web dashboard styled with **Tailwind CSS**, visualized via **Recharts**, and navigated using **React Router**.

### Core Architecture
```text
┌─────────────────────────────────────────────────────────────┐
│                     React 19 Frontend                       │
│  - Vite Bundler & Dev Server (Port 5173 / Static dist)      │
│  - Tailwind CSS Modern Dark Palette (Slate / Indigo)        │
│  - React Router v7 Multi-Page SPA Navigation                │
│  - Recharts Responsive SVG Data Visualizations              │
│  - Axios Client with Connection Fallback & Error Handling   │
└──────────────────────────────▲──────────────────────────────┘
                               │ HTTP / JSON REST APIs
┌──────────────────────────────▼──────────────────────────────┐
│                    FastAPI Backend (app.py)                 │
│  - Uvicorn Asynchronous ASGI Server (Port 8000)             │
│  - Static Asset Mounting & Single-Command Deployment        │
│  - CORS Middleware & Input Validation (Pydantic)            │
├─────────────────────────────────────────────────────────────┤
│                    Services Layer                           │
│  - DataService: Cached GTFS KPIs, fleet predictions & recs  │
│  - MLService: Joblib deserialization & live inference       │
│  - GTFSService: Multipart file upload & schema verification │
├─────────────────────────────────────────────────────────────┤
│                    Serialized ML Assets                     │
│  - models/random_forest_model.joblib (150 Trees, Gini)      │
│  - models/xgboost_model.joblib (Gradient-Boosted Trees)     │
│  - models/kmeans_model.joblib (K=3 Utilization Archetypes)  │
│  - models/dbscan_model.joblib (Spatial/Density Outliers)    │
│  - data/processed/scalers/ (StandardScaler & MinMaxScaler)  │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Frontend Application Architecture

The frontend application resides inside `frontend/` and provides 7 pages accessible via a collapsible sidebar navigation:

### Page Inventory & Functionality
1. **Overview Dashboard (`/`)**:
   - Executive network summary: 1,031 Routes, 44,892 Trips, 5,028 Stops.
   - Route classification distribution: Balanced (503 routes, 48.8%), Underutilized (269 routes, 26.1%), Overcrowded (259 routes, 25.1%).
   - Recharts Donut Pie Chart displaying fleet utilization proportions.
   - Recharts Bar Chart showing validation accuracy and macro F1 scores (100%) for Random Forest and XGBoost.
   - Network operating benchmarks: commercial speed (21.4 km/h), mean peak headway (14.2 min), and total AI proposals (602).

2. **GTFS File Upload (`/upload`)**:
   - Multi-file dropzone supporting `routes.txt`, `trips.txt`, `stops.txt`, `stop_times.txt`, `calendar.txt`, `calendar_dates.txt`.
   - Client-side and server-side mandatory header validation against GTFS specifications.
   - Live audit table reporting row counts, file sizes, missing columns, and null checks.
   - Ingestion readiness badge indicating whether the minimum 4 core GTFS files are satisfied.

3. **Route Clustering (`/clustering`)**:
   - K-Means operational archetypes:
     - Feeder Lines (Low Utilization, 70.2% of routes, mean 1.8 trips/day).
     - Radial Corridors (Moderate Utilization, 27.9% of routes, mean 14.2 trips/day).
     - Arterial Trunks (High Utilization, 1.8% of routes, mean 146.5 trips/day).
   - DBSCAN Anomaly Detection tab: detects 46 outlier routes (5.58%) possessing extreme trips or abnormal stop counts.
   - Recharts Line Chart illustrating the Elbow and Silhouette curve peaking at $K=3$ (Silhouette: 0.5739).
   - Filterable outlier inspection table.

4. **Model Predictions (`/predictions`)**:
   - Benchmark comparison between Random Forest Classifier and XGBoost Classifier.
   - Recharts horizontal bar chart highlighting top operational feature importances (`total_trips`, `scheduled_service_frequency`, `afternoon_service_count`, etc.).
   - Interactive Live Model Inference Sandbox: users input arbitrary daily trips, stops, and operating span to run real-time inference against the trained models.
   - Paginated, searchable, and filterable table of all 1,031 route predictions with class probabilities.

5. **Route Optimization (`/optimization`)**:
   - Algorithmic proposals across 4 operational strategies:
     - 25 Corridor Merge Candidates (Jaccard similarity $\ge 0.60$ or $\ge 25$ shared stops).
     - 572 Route Split Candidates (routes with $\ge 80$ stops or $\ge 120$ min scheduled duration).
     - Frequency Increases (headway relief for high-demand lines).
     - Service Reviews / Reductions (deadhead / feeder consolidation).
   - Search toolbar and strategy selector buttons with live counter badges.

6. **Scenario Comparison (`/scenario`)**:
   - Clear disclaimer distinguishing simulated timetable improvements from actual real-world GPS velocity or ticket measurements.
   - Comparative KPI matrix contrasting Baseline vs. Proposed Optimized scenarios:
     - Peak Headway: $-21.8\%$ (14.2 min $\rightarrow$ 11.1 min).
     - Network Headway: $-11.8\%$ (23.7 min $\rightarrow$ 20.9 min).
     - Journey Duration: $-15.0\%$ (60.1 min $\rightarrow$ 51.1 min).
     - Commercial Speed: $+6.5\%$ (21.4 km/h $\rightarrow$ 22.8 km/h).
     - Redundant Corridor Overlaps: $-3.2\%$ (-618 pairs).
   - Recharts comparative grouped bar chart.

7. **Reports & Downloads (`/reports`)**:
   - One-click direct CSV export cards with size and row indicators:
     - `routeranker_predictions.csv` (1,031 rows)
     - `routeranker_optimization.csv` (602 rows)
     - `routeranker_scenario.csv` (8 KPIs)
     - `routeranker_clustering.csv` (1,031 routes, 11 features)

---

## 3. Backend REST API Endpoints

The FastAPI backend exposes the following RESTful endpoints:

| Method | Endpoint | Description | Query / Body Parameters |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check | None |
| `GET` | `/api/overview` | Fleet KPIs and category distribution | None |
| `GET` | `/api/clustering` | K-Means and DBSCAN metrics and outliers | None |
| `GET` | `/api/predictions` | Paginated route classification predictions | `search`, `category`, `page`, `limit` |
| `GET` | `/api/models/comparison` | Random Forest vs. XGBoost metrics & importances | None |
| `POST` | `/api/predict/route` | Real-time prediction on custom route parameters | `RouteFeatureInput` JSON body |
| `GET` | `/api/optimization` | Algorithmic optimization recommendations | `strategy`, `search`, `page`, `limit` |
| `GET` | `/api/scenario-comparison`| Baseline vs. optimized simulated network KPIs | None |
| `POST` | `/api/upload` | Multipart GTFS file upload and validation | `files: List[UploadFile]` |
| `GET` | `/api/download/{type}` | Raw CSV file download for reports | `type`: `predictions`, `optimization`, etc. |

---

## 4. Execution & Deployment Instructions

### Option 1: Single-Command Production Run (Recommended)
The production React build is bundled inside `frontend/dist` and directly served by FastAPI.
```powershell
python run_backend.py
```
- Open browser to **`http://127.0.0.1:8000`** to interact with the full React dashboard.
- Open **`http://127.0.0.1:8000/docs`** to explore interactive Swagger API documentation.

### Option 2: Full-Stack Development Mode (With Hot Reloading)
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

