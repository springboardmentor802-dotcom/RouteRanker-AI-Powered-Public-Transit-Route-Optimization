# RouteRanker – AI-Powered Public Transit Route Optimization

## 1. Project Information

- **Internship:** Infosys Springboard Virtual Internship 7.0
- **Batch:** 04
- **Student:** Dharani Dharan M
- **Project Mentor:** Vijay Kumar
- **GitHub Branch:** student-dharani
- **Project Duration:** 8 Weeks

## 2. Project Abstract

RouteRanker is a machine learning-based decision-support system designed to analyze public transportation services and support route optimization.

The project uses Bengaluru BMTC GTFS data to identify scheduled route activity patterns, estimate passenger demand, classify simulated overcrowding conditions, and generate route optimization recommendations.

An interactive Streamlit dashboard enables users to explore route maps, model predictions, service recommendations, and optimization scenarios.

## 3. Project Objectives

- Analyze public transportation datasets.
- Identify overlapping routes and low scheduled service.
- Classify routes based on scheduled activity.
- Predict simulated overcrowding conditions using machine learning.
- Generate route optimization recommendations.
- Compare existing and simulated optimized service scenarios.
- Develop an interactive and user-friendly dashboard.

## 4. Dataset Description

The project uses Bengaluru BMTC GTFS data.

| Dataset Metric | Value |
|---|---:|
| Total routes | 4,434 |
| Active routes | 4,416 |
| Scheduled trips | 57,836 |
| Scheduled stop events | 1,540,686 |
| Hourly route profile records | 31,799 |
| Passenger estimation route-hour records | 31,652 |
| Routes without scheduled trips | 18 |

### Required GTFS Files

| File | Description |
|---|---|
| routes.txt | Bus route information |
| trips.txt | Scheduled trip information |
| stops.txt | Bus stop locations |
| stop_times.txt | Stop timings and sequences |
| calendar.txt | Service schedules |

### Passenger Estimation

Actual route-wise passenger counts were unavailable. Historical BMTC ridership data from OpenCity for 2019–2020 was used as a reference.

Approximately 3,310,000 daily passenger journeys were distributed across eligible routes and service hours using scheduled activity and peak-hour weighting.

An assumed capacity of 60 passengers per bus was used to simulate balanced and overcrowded conditions.

These estimates do not represent independently measured passenger demand.

## 5. System Architecture

GTFS Dataset → Data Collection → Data Cleaning → Feature Engineering → Exploratory Data Analysis → Data Preprocessing → Model Training → Model Inference → Route Optimization → Streamlit Dashboard

## 6. Milestone Implementation

### Milestone 1 – Data Collection and Feature Engineering

- Collected Bengaluru GTFS data.
- Validated route, trip, stop and calendar information.
- Processed missing values and duplicate records.
- Extracted time-based features.
- Calculated scheduled trip frequency and approximate route lengths.
- Generated route-level and hourly route profiles.

### Milestone 2 – Exploratory Data Analysis and Preprocessing

- Analyzed hourly scheduled service patterns.
- Created activity visualizations and heatmaps.
- Identified 1,043 validated low scheduled service routes.
- Identified 27 exact route sequence matches.
- Classified 22 route pairs as high-priority overlap candidates and 5 as potential variants.
- Prepared clustering and classification datasets.
- Scaled numerical features and separated training and validation data.

### Milestone 3 – Machine Learning and Route Optimization

Implemented four machine learning algorithms:

- K-Means Clustering
- DBSCAN Clustering
- Random Forest Classification
- XGBoost Classification

Generated route activity classifications, simulated overcrowding predictions, optimization recommendations and scenario comparison results.

### Milestone 4 – Dashboard Development and Reporting

Developed an interactive Streamlit application with:

- Login and signup functionality.
- Overview dashboard.
- GTFS data upload and validation.
- Google Maps route visualization.
- Route activity cluster visualization.
- AI-based simulated overcrowding predictions.
- Searchable route recommendations.
- Interactive optimization scenario comparison.
- Technical documentation and final project presentation.

## 7. Machine Learning Models

### K-Means Clustering

K-Means groups routes into three categories based on scheduled service activity.

| Activity Category | Number of Routes |
|---|---:|
| Low | 3,260 |
| Medium | 1,081 |
| High | 93 |
| Total | 4,434 |

Validation silhouette score: 0.602.

### DBSCAN Clustering

DBSCAN was used to identify density-based route groups and unusual scheduled activity patterns.

The exploratory full-dataset analysis identified two clusters and 76 noise records, with a silhouette score of approximately 0.825.

This score represents exploratory analysis rather than independent validation.

### Random Forest and XGBoost

Random Forest and XGBoost were trained to classify simulated balanced and overcrowded conditions.

XGBoost was selected as the final classification model following model evaluation and threshold tuning.

### Model Evaluation

| Evaluation Metric | XGBoost Result |
|---|---:|
| Validation accuracy | 98.26% |
| Precision | 79.55% |
| Recall | 43.21% |
| F1-score | 0.56 |
| Decision threshold | 0.85 |

The classification metrics are based on simulated labels. Accuracy alone does not fully describe model performance because overcrowded records are less frequent.

### Full-Dataset Predictions

| Prediction Category | Records |
|---|---:|
| Balanced | 31,264 |
| Overcrowded | 388 |
| Total | 31,652 |

## 8. Route Optimization

The application provides recommendations based on scheduled route activity.

| Activity Category | Recommendation |
|---|---|
| Low | Review scheduled service frequency |
| Medium | Maintain existing service frequency |
| High | Consider additional trips |

Route overlap candidates are identified for further review before making operational changes.

### Optimization Scenario Results

| Metric | Before | After |
|---|---:|---:|
| Simulated overcrowded route-hours | 811 | 0 |
| Total active trip slots | 113,046 | 113,935 |
| Maximum estimated utilization | 153.03% | 99.95% |

- Additional active trip slots: 889
- Affected routes: 438
- Assumed bus capacity: 60 passengers

The optimization scenario assumes sufficient additional trip slots. These results are simulated and do not demonstrate the elimination of actual overcrowding.

The baseline simulation labels and machine learning predictions are separate results.

## 9. Application Modules

### Login and Signup

Allows users to create accounts and sign in to the application. Account information is stored in a local SQLite database. Passwords are stored using salted password hashing.

### Overview Dashboard

Displays dataset statistics, route activity distribution and passenger scenario information.

### GTFS Data Upload

Allows users to upload required GTFS files, validate their availability and generate route profiles.

### Route Map and Clusters

Uses Google Maps to visualize selected bus routes, stops and scheduled activity classifications.

### AI Predictions

Displays simulated classification predictions with route, service hour and prediction status filters.

### Route Suggestions

Provides searchable route information, scheduled trip counts, activity categories and recommended planning actions.

### Optimization Comparison

Allows users to compare existing and simulated optimized scenarios using configurable assumptions and additional trip slot availability.

## 10. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Pandas and NumPy | Data processing and analysis |
| Scikit-learn | Preprocessing and machine learning |
| XGBoost | Classification |
| Streamlit | Interactive dashboard |
| SQLite | Local account storage |
| Google Maps API | Route visualization |
| Matplotlib and Altair | Data visualization |
| Joblib | Model storage and loading |
| HTML and CSS | User interface customization |
| GitHub | Version control |

## 11. Software Testing

### Backend Validation Results

| Milestone | Passed | Failed |
|---|---:|---:|
| Milestone 1 | 19 | 0 |
| Milestone 2 | 21 | 0 |
| Milestone 3 | 39 | 0 |
| Total | 79 | 0 |

### Functional Test Cases

| Test ID | Module | Test Scenario | Test Steps | Test Data | Expected Result | Actual Result | Status | Remarks |
|---|---|---|---|---|---|---|---|---|
| TC01 | Authentication | Valid account login | Enter registered credentials and sign in | Valid local account | Dashboard opens | Dashboard opened | PASS | Manual test |
| TC02 | GTFS Upload | Upload required files | Upload all five GTFS files and process | Bengaluru GTFS | Generate route profiles | Profiles generated | PASS | Manual test |
| TC03 | GTFS Upload | Missing required files | Upload an incomplete dataset | routes.txt only | Identify missing files | Missing files displayed | PASS | Manual test |
| TC04 | Route Map | Select a bus route | Open route map and select a route | Bengaluru route | Display route and stops | Route and stops displayed | PASS | Manual test |
| TC05 | AI Predictions | View prediction results | Open predictions and apply filters | Route-hour records | Display matching results | Prediction results displayed | PASS | Manual test |
| TC06 | Route Suggestions | Search by route | Select a route from the available list | Scheduled route | Display route details and recommendation | Recommendation displayed | PASS | Manual test |
| TC07 | Optimization | Default optimization scenario | Run scenario with sufficient additional slots | Capacity 60 | Display simulated comparison | 811 to 0 overcrowded route-hours displayed | PASS | Manual test |
| TC08 | Optimization | No additional trip slots | Set additional slot budget to zero | Zero additional slots | Baseline overcrowding remains unchanged | 811 overcrowded route-hours retained | PASS | Manual test |

### Possible Failure Scenarios

**Failure Scenario 1: Missing GTFS Files**

The application cannot generate complete route profiles when mandatory GTFS files are missing. Required file validation identifies missing inputs before processing.

**Failure Scenario 2: Missing or Invalid Google Maps API Key**

Route map functionality may fail when an API key is missing, invalid or restricted incorrectly. A valid API key must be configured before using Google Maps functionality.

### Additional Validation

- Python syntax validation completed.
- Dependency consistency checked using pip check.
- Dashboard functionality tested locally.
- Backend dataset and model validation completed.

The completed checks do not represent a comprehensive security, performance or cloud deployment audit.

## 12. Installation and Execution

Install the required dependencies:

    python -m pip install -r requirements.txt

Launch the application:

    python app_launcher.py

Alternatively:

    python -m streamlit run app.py

Open the local dashboard at:

    http://localhost:8501

Configure a valid GOOGLE_MAPS_API_KEY for map functionality.

API keys, passwords, local account databases and private configuration files must not be committed to GitHub.

## 13. Deployment Recommendation

The application currently runs successfully in the local development environment.

Streamlit Community Cloud is recommended for online deployment.

Cloud deployment requires repository administrator permission, dependency compatibility verification, secure credential configuration and appropriate persistent account storage.

Cloud deployment has not yet been completed.

## 14. Project Limitations

- Actual route-wise passenger counts were unavailable.
- Passenger demand and overcrowding are estimated or simulated.
- Scheduled GTFS data does not represent live vehicle movement.
- Real-time GPS and passenger feeds are not integrated.
- Fleet availability, driver schedules and operational costs require further evaluation.
- Local SQLite account storage requires additional planning for cloud deployment.

## 15. Future Enhancements

- Integrate actual passenger ridership data.
- Implement real-time vehicle tracking.
- Improve overcrowding prediction using measured passenger counts.
- Include fleet and driver availability constraints.
- Introduce secure cloud-based account storage.
- Extend analysis to additional cities.

## 16. Individual Contribution

My individual contribution includes Bengaluru dataset collection and preprocessing, feature engineering, exploratory data analysis, machine learning model development and evaluation, route optimization, Streamlit dashboard development, login and signup functionality, Google Maps integration, application testing and technical documentation.

## 17. Conclusion

RouteRanker demonstrates how machine learning and scheduled public transportation data can support route analysis and service planning.

The project integrates data processing, clustering, classification, optimization and interactive visualization into a single dashboard.

The application provides a foundation for transportation decision support, with further improvements dependent on actual passenger data and operational validation.

## 18. References

- Bengaluru BMTC GTFS dataset
- OpenCity BMTC historical ridership data, 2019–2020
- GTFS documentation: https://gtfs.org/
- Streamlit documentation: https://docs.streamlit.io/
- Scikit-learn documentation: https://scikit-learn.org/
- XGBoost documentation: https://xgboost.readthedocs.io/
- Google Maps documentation: https://developers.google.com/maps

## 19. License

MIT License. See the LICENSE file in the repository.