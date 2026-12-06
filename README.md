#  RouteRanker
## Delhi Transit Intelligence & Evidence-Based Route Analysis

**Turning public transit schedules and observed ticketing data into actionable analytical insights.**

<p align="center">

[🚀 Open Live Dashboard](https://routeranker-delhi-dashboard-xsujcbg6n8fb2z9aymhsgu.streamlit.app/) · [📂 Project Repository](https://github.com/springboardmentor802-dotcom/RouteRanker-AI-Powered-Public-Transit-Route-Optimization/tree/student-knikithagoud) · [🌐 Deployment Repository](https://github.com/KNikithaGoud/RouteRanker-Delhi-Dashboard)

</p>

---

## 📌 Project Overview

RouteRanker is a Python-based public transit analytics and decision-support prototype focused on Delhi's bus network.

The project combines **General Transit Feed Specification (GTFS) schedule data** with supplemental observed passenger ticketing records to investigate scheduled service patterns, passenger activity, route characteristics, and potential areas for operational review.

It brings together data validation, feature engineering, exploratory analysis, machine-learning evaluation, route-level evidence analysis, and an interactive Streamlit dashboard.

The objective is to support more informed public transit planning through transparent, data-driven analysis—not to claim that operational improvements have already been implemented.

## 🎯 What RouteRanker Delivers

- **GTFS data validation:** Examines route, trip, stop, service-calendar, and stop-time relationships.
- **Observed ticketing integration:** Connects October 2026 passenger ticketing records with identifiable Delhi GTFS routes.
- **Passenger demand analysis:** Examines recorded passenger activity by route, date, and hour.
- **Machine-learning evaluation:** Compares passenger prediction approaches against held-out observations.
- **Route investigation:** Screens scheduled-service patterns and evaluates selected route candidates using available evidence.
- **Frequency scenario analysis:** Explores hypothetical timetable adjustments without claiming real-world implementation.
- **Interactive dashboard:** Presents analytical findings through a deployed Streamlit application.

---

## 📊 Project at a Glance

| Evidence area | Verified project result |
|---|---:|
| GTFS routes | 2,403 |
| GTFS trips | 89,393 |
| GTFS stop-time events | 3,724,320 |
| Raw October ticketing records | 2,559,899 |
| Raw recorded passengers | 2,753,606 |
| Uniquely mapped ticketing records | 1,044,671 |
| Uniquely mapped passengers | 1,123,642 |
| Uniquely mapped GTFS routes | 969 |
| Route-date-hour ticketing observations | 194,790 |

*These figures describe the audited Delhi feed and October 2026 ticketing dataset. Ticketing coverage is partial; unmatched and ambiguous route labels are not treated as confirmed matches.*

---

## 🖥️ Live Interactive Dashboard

Explore the Delhi Transit Intelligence dashboard:

### [Launch RouteRanker Dashboard →](https://routeranker-delhi-dashboard-xsujcbg6n8fb2z9aymhsgu.streamlit.app/)

The dashboard provides an interactive view of the project's analytical outputs, including:

- GTFS and ticketing data coverage
- Route-level scheduled-service characteristics
- Observed passenger activity
- Passenger-demand model evaluation
- Route screening and frequency analysis
- Comparative evidence and analytical summaries

The application reads existing analytical outputs. It does not retrain models, modify bus schedules, or demonstrate implemented operational changes.

---

## 🔍 Data Sources and Evidence

### 1. Delhi GTFS schedule data

The primary schedule dataset combines the available DTC and DIMTS bus feed information.

The audited feed contains:

- 2,403 routes
- 89,393 trips
- 3,724,320 stop-time events

The feed's scheduled service information is used to derive route and timetable characteristics.

**Important:** Scheduled departures represent planned service, not proof that a bus operated or that passengers boarded it.

### 2. October 2026 passenger ticketing data

Supplemental ticketing records provide observed passenger information that is not available in the GTFS schedule itself.

The matching workflow uses normalized route labels and supporting route evidence to connect ticketing records with GTFS routes.

| Ticketing evidence | Records |
|---|---:|
| Raw records | 2,559,899 |
| Uniquely mapped records | 1,044,671 |
| Unmatched route-label records | 885 |
| Ambiguous route-label records | 405 |
| Uniquely mapped GTFS routes | 969 |

Approximately **40.8% of raw ticketing records** were uniquely mapped.

Unmatched and ambiguous records are kept separate rather than being assigned speculative route matches.

### 3. Date-aware schedule and passenger comparison

The project compares observed ticketing activity with schedule information using route, date, and hour.

The resulting comparison contains 442,233 route-date-hour combinations:

- 166,655 with both schedule and ticketing evidence
- 247,443 with schedule evidence only
- 28,135 with ticketing evidence but no corresponding schedule evidence

This distinction is important: missing schedule evidence does not automatically mean that a bus service did not operate.

---

## 🤖 Passenger Demand Model Evaluation

RouteRanker evaluates passenger prediction using observed ticketing records rather than treating scheduled trip counts as actual passenger demand.

The model dataset contains:

| Dataset split | Observations |
|---|---:|
| Training period | 149,726 |
| Testing period | 45,064 |
| Training dates | October 1–24, 2026 |
| Testing dates | October 25–31, 2026 |

### Model comparison

The project evaluates a weekday/weekend route-hour calendar baseline alongside machine-learning models.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Route-hour baseline | 2.4599 | 4.3484 | 0.7587 |
| Weekday/weekend calendar baseline | **2.3366** | **3.9829** | **0.7976** |
| Random Forest | 3.0990 | 5.3999 | 0.6279 |
| XGBoost | 3.3480 | 6.4774 | 0.4646 |

**Key finding:** The weekday/weekend calendar baseline achieved the strongest test performance among the evaluated approaches.

This is an important result: more complex machine-learning models did not outperform the simpler calendar baseline on this dataset.

The test set also contains very limited unseen-route evidence, so the results should not be interpreted as proof of generalization to entirely new routes.

---

## 🛣️ Route Analysis and Optimization Evidence

RouteRanker investigates potential areas for transit-service review using schedule characteristics and available passenger observations.

The analysis includes:

- Scheduled trip frequency and service-day patterns
- Route and stop-pattern comparisons
- Headway and service-gap analysis
- Candidate route screening
- Passenger coverage comparisons
- Hypothetical frequency-adjustment scenarios

### Evidence-based interpretation

A route with relatively few scheduled trips may deserve further investigation, but low scheduled frequency alone does not establish low passenger demand or operational inefficiency.

Similarly, passenger comparisons must account for ticketing coverage and route-matching confidence.

Frequency adjustments are evaluated as **hypothetical scenarios**, not implemented timetable changes.

No measured before-and-after operational improvement is claimed.

---

## ⚙️ Technology Stack

| Technology | Role |
|---|---|
| Python | Data processing and analysis |
| Pandas / NumPy | Data preparation and numerical analysis |
| Scikit-learn | Machine-learning evaluation and clustering |
| XGBoost | Passenger-model comparison |
| Plotly | Interactive visualizations |
| Streamlit | Interactive dashboard |
| Git / GitHub | Version control and project management |

---

## 🏗️ Project Workflow

```text
Delhi GTFS Schedule Data
          +
October 2026 Ticketing Data
          |
          v
    Data Validation
          |
          v
 Route Matching & Evidence Integration
          |
          v
 Feature Engineering & EDA
          |
          v
 Passenger and Schedule Analysis
          |
          v
 Model Evaluation & Route Investigation
          |
          v
 Frequency Scenario Analysis
          |
          v
 Streamlit Dashboard
          |
          v
 Evidence-Based Decision Support
```

---

## 📁 Repository Structure

```text
RouteRanker-Team/
│
├── .streamlit/
│   └── config.toml
│
├── dataset/
│   └── Local GTFS source feeds
│
├── external_data/
│   └── delhi_ticketing_oct2026/
│
├── processed_data/
│   ├── Delhi route features
│   ├── Passenger demand outputs
│   ├── Model evaluation results
│   ├── Optimization evidence
│   └── Validation outputs
│
├── reports/
│   └── DELHI_FINAL_PROJECT_REPORT.md
│
├── scripts/
│   └── Analysis and model scripts
│
├── app.py
├── requirements.txt
└── README.md
```

The repository also contains additional validation scripts, analytical outputs, and supporting documentation.

---

## 🚀 Run the Dashboard Locally

### Prerequisites

- Python 3.10 or later
- Git
- pip

### 1. Clone the official project repository

```powershell
git clone --branch student-knikithagoud https://github.com/springboardmentor802-dotcom/RouteRanker-AI-Powered-Public-Transit-Route-Optimization.git

cd RouteRanker-AI-Powered-Public-Transit-Route-Optimization
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Launch the dashboard

```powershell
python -m streamlit run app.py
```

Streamlit will display a local URL in the terminal.

### Reproducing the complete analysis

Dashboard execution and full analytical reproduction have different data requirements.

The dashboard uses committed processed evidence files. Rebuilding the complete analysis may require the original GTFS source files and ticketing inputs, which are not all distributed with the repository.

Obtain source datasets from their authorized providers and follow their licensing and usage conditions.

---

## ⚠️ Limitations and Responsible Interpretation

RouteRanker is an analytical and decision-support prototype, not a live transit-control or operational optimization system.

The following limitations apply:

- Ticketing records could be uniquely mapped for approximately 40.8% of the raw source records.
- Unmatched and ambiguous route labels remain excluded from confirmed route-level matching.
- GTFS schedules describe planned service and do not establish actual vehicle operation.
- Ticketing records provide observed recorded passengers, not a complete measure of all passenger journeys.
- Passenger-model performance is evaluated on the available October 2026 data and may not generalize to other periods.
- The evaluated unseen-route test evidence is limited.
- Frequency-adjustment results are simulations, not implemented changes.
- No actual traffic prediction, real-time bus tracking, or measured operational improvement is claimed.

These limitations are retained to make the project's conclusions transparent and reproducible.

---

## 🔮 Future Scope

Potential extensions include:

- Integrating additional verified passenger datasets.
- Improving route-label matching and evidence coverage.
- Testing passenger models on additional time periods.
- Validating route-level service scenarios with transit operators.
- Incorporating reliable real-time vehicle and traffic information where available.
- Extending the dashboard with additional verified operational datasets.

---

## 📄 Final Project Report

For the detailed methodology, validation results, model evaluation, route investigations, and limitations, refer to:

`reports/DELHI_FINAL_PROJECT_REPORT.md`

---

## 👩‍💻 Project Information

**Project:** RouteRanker – Delhi Transit Intelligence

**Focus:** Public Transit Analytics and Evidence-Based Route Analysis

**Primary submission repository:** [RouteRanker – student-knikithagoud](https://github.com/springboardmentor802-dotcom/RouteRanker-AI-Powered-Public-Transit-Route-Optimization/tree/student-knikithagoud)

**Streamlit deployment repository:** [RouteRanker Delhi Dashboard](https://github.com/KNikithaGoud/RouteRanker-Delhi-Dashboard)

**Live application:** [Open RouteRanker](https://routeranker-delhi-dashboard-xsujcbg6n8fb2z9aymhsgu.streamlit.app/)

---

<p align="center">

**RouteRanker — From Transit Data to Evidence-Based Insights.**

</p>