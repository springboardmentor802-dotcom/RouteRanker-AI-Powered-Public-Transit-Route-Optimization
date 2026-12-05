# RouteRanker - AI-Powered Public Transit Route Optimization

## Project Overview
A machine learning-based public transit decision-support system developed using Bengaluru BMTC GTFS data.

## Internship Details
- Infosys Springboard Virtual Internship 7.0
- Batch: 04
- Student: Dharani Dharan M
- Mentor: Vijay Kumar
- Branch: student-dharani

## Dataset
- Total routes: 4,434
- Active routes: 4,416
- Scheduled trips: 57,836
- Scheduled stop events: 1,540,686
- Passenger estimation route-hour records: 31,652

## Application Features
- Login and Signup
- Overview Dashboard
- GTFS Data Upload and Validation
- Google Maps Route Visualization
- Route Activity Clustering
- AI Predictions
- Route Suggestions
- Optimization Comparison

## Machine Learning Models
- K-Means
- DBSCAN
- Random Forest
- XGBoost

## Model Performance
- K-Means validation silhouette: 0.602
- XGBoost validation accuracy: 98.26%
- Precision: 79.55%
- Recall: 43.21%
- F1-score: 0.56
- Decision threshold: 0.85

Classification metrics are based on simulated labels.

## Optimization Results
- Simulated overcrowded route-hours: 811 to 0
- Additional active trip slots: 889
- Affected routes: 438

Results are based on estimated demand, assumed capacity and sufficient additional trip slots.

## Testing
- Milestone 1: 19/19 passed
- Milestone 2: 21/21 passed
- Milestone 3: 39/39 passed
- Total: 79/79 validation checks passed

## Technology Stack
Python, Pandas, NumPy, Scikit-learn, XGBoost, Streamlit, SQLite, Google Maps API, Matplotlib, Altair and GitHub.

## Installation
Install dependencies:

    python -m pip install -r requirements.txt

Launch the application:

    python app_launcher.py

Alternatively:

    python -m streamlit run app.py

Configure GOOGLE_MAPS_API_KEY for map functionality. Never commit private credentials.

## Documentation
See docs/technical_documentation.md.

## Deployment
The application currently runs locally. Streamlit Community Cloud deployment is recommended, subject to repository permissions and compatibility checks.

## Limitations
Passenger demand is estimated using historical ridership. Overcrowding results are simulated, not measured in real time. Operational and fleet constraints require further evaluation.

## License
MIT License.
