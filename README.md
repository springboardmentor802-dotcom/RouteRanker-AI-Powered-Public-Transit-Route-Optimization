# 🚌 RouteRanker – AI-Powered Public Transit Route Optimization

An interactive, machine-learning-powered public transportation analytics and route optimization platform built using **Python and Streamlit**.

RouteRanker analyses public transit networks using GTFS (General Transit Feed Specification) data to identify route patterns, discover overlapping routes, detect potential route-splitting candidates, and explore route clusters through machine learning.

The project combines data analysis, machine learning, optimization techniques, and interactive visualizations into a unified dashboard designed to support data-driven public transportation planning.

---

## 📌 Project Overview

Public transportation networks often contain routes with overlapping stop coverage, uneven service patterns, and potentially inefficient route structures.

RouteRanker aims to address these challenges by analysing route-level information and providing analytical insights that can support transportation planners in reviewing existing networks.

The application uses processed GTFS datasets and machine-learning models to:

- Analyse route characteristics and scheduled service activity.
- Identify routes with substantial shared-stop overlap.
- Explore potential route-merging opportunities.
- Identify long-route candidates for further splitting analysis.
- Group similar routes using clustering algorithms.
- Classify routes into Short, Medium, and Long categories.
- Present analytical results through an interactive Streamlit dashboard.

**Important:** RouteRanker is a decision-support and analytical tool. Its recommendations are intended for further investigation and do not automatically approve or implement real-world route changes.

---

## 🎯 Project Objectives

1. Analyse public transportation datasets using GTFS data.
2. Perform exploratory data analysis and route-level feature engineering.
3. Identify relationships between route length, scheduled trips, stops, and route overlap.
4. Apply machine-learning techniques to discover route patterns.
5. Develop route-merging and route-splitting analysis modules.
6. Build an interactive dashboard for visualizing network analytics and model results.
7. Provide an accessible interface for exploring transportation network insights.

---

## 🏗️ System Architecture

The project follows a modular workflow that separates data preparation, model development, optimization analysis, and dashboard visualization.

```text
             GTFS DATASETS
                   |
                   v
          DATA PREPROCESSING
                   |
                   v
         FEATURE ENGINEERING
                   |
                   v
       EXPLORATORY DATA ANALYSIS
                   |
                   v
       PROCESSED DATASETS (CSV)
                   |
          +--------+--------+
          |        |        |
          v        v        v
       K-MEANS  DBSCAN   XGBOOST
       MODEL    MODEL    MODEL
          |        |        |
          +--------+--------+
                   |
                   v
        ROUTE OPTIMIZATION
                   |
          +--------+--------+
          |                 |
          v                 v
     ROUTE MERGING     ROUTE SPLITTING
       ANALYSIS           ANALYSIS
          |                 |
          +--------+--------+
                   |
                   v
          STREAMLIT DASHBOARD
                   |
                   v
       INTERACTIVE VISUALIZATION
```

---

## 🗂️ Project Structure

The repository is organized into separate modules for application development, processed datasets, and analytical functionality.

```text
Route_Ranker_Streamlit/
│
├── app.py
│
├── data/
│   ├── route_features.csv
│   ├── routes_preprocessed.csv
│   ├── route_stop_map.csv
│   ├── overlap_df.csv
│   └── route_hourly_usage.csv
│
├── utils/
│   ├── data_loader.py
│   └── optimization.py
│
├── requirements.txt
│
├── README.md
│
└── references_Optimization_notebook.ipynb
```

*Note: This represents the intended application structure. Adjust the filenames above if your final repository uses different names or additional modules.*

---

## 📊 Dataset Description

RouteRanker uses data following the General Transit Feed Specification (GTFS), a standardized format for describing public transportation schedules and network information.

The application uses previously processed CSV files rather than repeating the complete GTFS preprocessing workflow every time the dashboard starts.

### Processed datasets

| Dataset | Description |
|---|---|
| `route_features.csv` | Contains engineered route-level features such as route length, total trips, active hours, unique stops, and overlap information. |
| `routes_preprocessed.csv` | Contains the scaled and encoded feature matrix used for clustering models. |
| `route_stop_map.csv` | Maps route identifiers to their associated stop identifiers. |
| `overlap_df.csv` | Contains route-pair relationships, shared-stop counts, and overlap percentages. |
| `route_hourly_usage.csv` | Contains hourly scheduled activity information for individual routes. |

### Important route-level features

- `avg_route_length_km`
- `total_trips`
- `total_scheduled_stop_records`
- `active_hours`
- `avg_hourly_stop_records`
- `total_unique_stops`
- `overlapping_routes`
- `total_shared_stops`

These features form the analytical foundation for route comparison, clustering, classification, and optimization.

---

## 🤖 Machine Learning Models

RouteRanker incorporates three machine-learning approaches to explore patterns in public transportation networks.

### 1. K-Means Clustering

K-Means is used to group routes with similar characteristics based on their engineered and preprocessed features.

**Implementation:**
- Algorithm: K-Means Clustering
- Number of clusters: 4
- Random state: 42
- Initialization: 10

**Evaluation metrics:**

| Metric | Result |
|---|---:|
| Number of clusters | 4 |
| Inertia (WCSS) | 9,924.96 |
| Silhouette Score | 0.2196 |
| Davies-Bouldin Index | 1.3805 |
| Calinski-Harabasz Score | 846.01 |

The dashboard displays cluster distributions, route assignments, and evaluation metrics.

### 2. DBSCAN Clustering

DBSCAN (Density-Based Spatial Clustering of Applications with Noise) identifies dense groups of similar routes and detects routes that do not belong to any identified cluster.

**Implementation:**

| Parameter | Value |
|---|---:|
| Algorithm | DBSCAN |
| Epsilon (`eps`) | 1.0 |
| Minimum Samples | 5 |
| Clusters excluding noise | 7 |
| Noise routes | 190 |
| Noise share | 7.9% |

The dashboard provides interactive parameter controls and visualizes cluster assignments and noise points.

A DBSCAN noise label indicates that a route was not assigned to a dense cluster under the selected parameters. It does not automatically indicate poor route performance.

### 3. XGBoost Classification

XGBoost is used to classify routes into three route-length categories:

- Short
- Medium
- Long

The target variable is generated using the 33rd and 66th percentile thresholds of average route length.

To avoid target leakage, `avg_route_length_km` is excluded from the predictor features.

**Model configuration:**

| Parameter | Value |
|---|---|
| Model | XGBClassifier |
| Number of estimators | 200 |
| Maximum depth | 5 |
| Learning rate | 0.05 |
| Subsample | 0.8 |
| Column sample by tree | 0.8 |
| Objective | Multi-class classification |
| Evaluation metric | Multi-class log loss |

**Validation Performance:**

<details>
<summary>View classification report</summary>

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Short | 0.849 | 0.849 | 0.849 | 159 |
| Medium | 0.688 | 0.692 | 0.690 | 159 |
| Long | 0.809 | 0.804 | 0.806 | 163 |
| Accuracy | — | — | 0.782 | 481 |
| Macro Average | 0.782 | 0.782 | 0.782 | 481 |
| Weighted Average | 0.782 | 0.782 | 0.782 | 481 |

</details>

**Validation Accuracy: 78.17%**

The confusion matrix and classification report are available in the dashboard.

---

## ⚙️ Route Optimization Module

RouteRanker includes an optimization workspace designed to identify route relationships and potential network improvement opportunities.

### 1. Route Merging Analysis

The route-merging module analyses pairs of routes based on their shared stops and overlap percentages.

The overlap classification follows these thresholds:

| Category | Overlap Percentage |
|---|---|
| High Overlap | ≥ 70% |
| Moderate Overlap | ≥ 40% and < 70% |
| Low Overlap | < 40% |

**Observed results:**

| Indicator | Count |
|---|---:|
| High-overlap route pairs | 357 |
| Moderate-overlap route pairs | 2,586 |
| Total route pairs assessed | 207,692 |

The module provides:
- Adjustable minimum overlap percentage.
- Recommendation category filters.
- Maximum route-pair display controls.
- Route-pair comparison tables.
- Shared-stop and overlap visualizations.

These results help identify route pairs that may deserve further operational review.

### 2. Route Splitting Analysis

The route-splitting module identifies long-route candidates for further investigation.

It supports the examination of:
- Route length.
- Route-level characteristics.
- Potential splitting candidates.
- Route-related optimization indicators.

The dashboard overview reports **223 long-route split candidates**.

These are analytical candidates, not confirmed splitting decisions. Actual route redesign requires additional checks involving geography, stop sequences, service patterns, and operational constraints.

---

## 🖥️ Streamlit Dashboard

RouteRanker provides an interactive web application built using Streamlit.

The dashboard is divided into four major workspaces.

### 1. Overview

The Overview page provides a summary of the transportation network.

Key indicators include:

- Routes analysed.
- Unique stops.
- Route-stop links.
- Route pairs assessed.
- Route-length distribution.
- Optimization signals.

### 2. Network Analytics

This workspace allows users to explore route-level characteristics through interactive visualizations.

Features include:

- Route feature comparison.
- Interactive scatter plots.
- Horizontal and vertical feature selection.
- Route-type grouping.
- Hourly scheduled activity analysis.
- Individual route selection.

### 3. Route Optimization

This workspace presents route-merging and route-splitting analysis.

Features include:

- Shared-stop overlap analysis.
- High, moderate, and low overlap classification.
- Adjustable overlap thresholds.
- Recommendation filters.
- Route-pair comparison tables.
- Long-route splitting indicators.

### 4. Model Insights

This workspace provides access to the machine-learning results.

It includes:

- K-Means cluster analysis.
- Cluster distribution visualizations.
- Clustering evaluation metrics.
- DBSCAN parameter adjustment.
- DBSCAN noise detection.
- XGBoost route classification.
- Classification reports and confusion matrix.

---

## 📸 Dashboard Preview

### Overview

![RouteRanker Overview](screenshots/overview.png)

### Network Analytics

![Network Analytics](screenshots/network_analytics.png)

### Route Optimization

![Route Optimization](screenshots/route_optimization.png)

### Machine Learning Insights

![Model Insights](screenshots/model_insights.png)

*To display these images on GitHub, create a `screenshots` folder in the repository and upload the corresponding images using the filenames shown above. If you use different filenames, update the Markdown image paths.*

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical computations |
| Scikit-learn | Data preprocessing, clustering, and evaluation |
| XGBoost | Classification model |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| Plotly | Interactive dashboard visualizations |
| Streamlit | Web application development |
| Git & GitHub | Version control and repository hosting |
| Streamlit Community Cloud | Application deployment |

---

## 🚀 Installation and Setup

Follow these steps to run RouteRanker locally.

### Prerequisites

- Python installed on your system.
- Git installed on your system.
- Visual Studio Code or another Python IDE.
- Access to the RouteRanker repository.

### Step 1: Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Route_Ranker_Streamlit.git
```

Navigate to the project directory:

```bash
cd Route_Ranker_Streamlit
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 4: Run the application

```bash
python -m streamlit run app.py
```

The application will open in your browser, generally at:

```text
http://localhost:8501
```

---

## ☁️ Deployment

RouteRanker can be deployed using Streamlit Community Cloud.

### Deployment steps

1. Upload the complete project to a GitHub repository.
2. Ensure that `app.py` is available in the repository.
3. Include `requirements.txt` with the required Python dependencies.
4. Ensure that all required utility modules and processed datasets are uploaded.
5. Open [Streamlit Community Cloud](https://share.streamlit.io/).
6. Sign in using your GitHub account.
7. Select **Create app**.
8. Choose the RouteRanker repository.
9. Select the correct branch, usually `main`.
10. Set the main file path to `app.py`.
11. Click **Deploy**.

After deployment, Streamlit Community Cloud will install the dependencies and launch the application.

---

## 📈 Project Outcomes

The completed RouteRanker dashboard brings together route-level analytics, optimization indicators, and machine-learning results.

Major outcomes include:

- Analysis of 2,403 public transportation routes.
- Examination of 10,559 unique stops.
- Analysis of 98,656 route-stop relationships.
- Assessment of 207,692 route pairs.
- Identification of high and moderate overlap route pairs.
- Identification of 223 long-route splitting candidates.
- Development of K-Means and DBSCAN clustering workflows.
- Development of an XGBoost classification model achieving 78.17% validation accuracy.
- Implementation of an interactive Streamlit dashboard.
- Deployment through Streamlit Community Cloud.

---

## ⚠️ Limitations and Future Improvements

Although RouteRanker provides a foundation for route-level analytics and optimization, several improvements can be explored.

### Current limitations

- The deployed dashboard uses preprocessed datasets rather than processing newly uploaded GTFS feeds.
- Route overlap alone cannot establish whether two routes should be merged.
- Scheduled activity records are not equivalent to actual passenger ridership.
- DBSCAN noise points do not necessarily represent inefficient routes.
- Route-length classification does not directly measure route performance or passenger demand.
- Operational recommendations require additional geographic and transportation-planning validation.

### Future improvements

- Add support for uploading and processing new GTFS datasets.
- Integrate geospatial route maps and stop-level visualization.
- Incorporate actual passenger demand and ridership datasets.
- Explore additional optimization algorithms.
- Compare different clustering and classification approaches.
- Add interactive before-and-after route optimization scenarios.
- Improve model interpretability using feature importance and explainability techniques.
- Introduce automated reporting and downloadable analysis summaries.

---

## 👨‍💻 Project Information

**Project Name:** RouteRanker – AI-Powered Public Transit Route Optimization

**Project Type:** Data Science / Machine Learning / Transportation Analytics

**Project Phase:** Milestone 4 – Visualization and Final Report

**Internship:** Infosys Springboard Internship

**Mentor:** Vijay Kumar

**Primary Application:** Streamlit Dashboard

---

## 📄 License

This project is developed for educational, research, and internship purposes.

If you intend to distribute or reuse this project, add an appropriate open-source license to the repository.

---

## ⭐ Acknowledgements

Special thanks to the Infosys Springboard Internship programme for providing the opportunity to work on this project.

Thanks to the open-source Python community and the developers of Streamlit, Scikit-learn, Pandas, NumPy, Plotly, and XGBoost for providing the tools used in this project.

---

**RouteRanker – Making Public Transportation Networks More Understandable Through Data and Machine Learning.**
