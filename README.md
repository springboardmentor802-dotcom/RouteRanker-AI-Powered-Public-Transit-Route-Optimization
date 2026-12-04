# 🚌 RouteRanker — AI-Powered Public Transit Route Optimization

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-189AB4?style=for-the-badge&logo=xgboost&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)

RouteRanker is a machine learning-based application designed to analyze public bus corridors, identify overcrowded and underutilized routes, and explore potential service improvements. It combines predictive modeling, geospatial routing, and interactive visualizations in a Streamlit dashboard.

---

## Problem Statement

Public transit systems often struggle to balance passenger demand with available resources.

- **Overcrowding:** High passenger demand and insufficient trip frequency can lead to congested buses and longer waiting times.
- **Underutilization:** Excess trips on low-demand routes can result in inefficient use of fuel, fleet capacity, and operating budgets.
- **Planning Challenges:** Evaluating alternative service configurations can be difficult without data-driven insights.

RouteRanker addresses these challenges through ML-based route classification and a what-if optimization engine that helps explore potential operational improvements.

---

## Features

### Live Route Simulator

- Search locations across Indian cities using Photon API with Nominatim fallback.
- Visualize primary and alternative relief routes on interactive OpenStreetMap-based maps.
- View estimated route distance and travel time.
- Explore trip frequency and stop-count adjustments using grid-search-based optimization.
- Analyze prediction confidence through an interactive Plotly gauge.

### Session Analytics

- Automatically tracks simulated corridors using Streamlit session state.
- Displays route status distribution and key performance indicators.
- Compares predicted conditions before and after optimization.
- Visualizes passenger demand against trip frequency.
- Provides interactive route comparison tables.

### Bulk CSV Optimizer

- Upload and validate multiple routes for batch analysis.
- Generate predictions and optimization suggestions across corridors.
- Explore route statistics and filter results by status.
- Export optimized results as a downloadable CSV.

---

## Workflow

1. Route data is entered manually or uploaded through a CSV file.
2. Input features are validated and scaled using the trained StandardScaler.
3. The XGBoost classifier predicts the route's operational category.
4. A grid search evaluates alternative trip frequency and stop-count configurations.
5. Results are presented through interactive maps, charts, and comparison tables.

---

## System Architecture

```mermaid
flowchart TD
    A[User Input / CSV Upload] --> B[Streamlit Dashboard]
    B --> C[Input Validation]
    C --> D[StandardScaler]
    D --> E[XGBoost Classifier]

    E --> F{Route Status}
    F --> G[Underutilized]
    F --> H[Overcrowded]
    F --> I[Balanced]

    E --> J[What-If Optimization]
    J --> K[Grid Search]
    K --> L[Suggested Configuration]

    B --> M[Geocoding]
    M --> N[Photon / Nominatim]
    N --> O[OSRM Routing]
    O --> P[Folium Map]

    E --> Q[Session Analytics]
    L --> Q
    Q --> R[Plotly Charts]
    Q --> S[CSV Export]
```

---

## Tech Stack

| Category | Technologies |
|---|---|
| Dashboard | Streamlit, Custom CSS |
| Machine Learning | Scikit-learn, K-Means, XGBoost |
| Data Processing | Pandas, NumPy |
| Model Persistence | Joblib |
| Geospatial | OpenStreetMap, Folium, OSRM |
| Geocoding | Photon, Nominatim |
| Visualization | Plotly |

---

## Project Structure

```text
RouteRanker/
│
├── .streamlit/
├── app.py
├── scaler.joblib
├── xgb_model.joblib
├── master_route_data.csv
│
├── DataColleectionANDFeatureEngineering.ipynb
├── EDA.ipynb
├── PreProcessing.ipynb
├── PreProcessingANDmodelTraining.ipynb
│
├── requirements.txt
└── README.md
```

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/aaryan01313/RouteRanker-AI-Powered-Public-Transit-Route-Optimization.git
cd RouteRanker-AI-Powered-Public-Transit-Route-Optimization
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
streamlit run app.py

```

