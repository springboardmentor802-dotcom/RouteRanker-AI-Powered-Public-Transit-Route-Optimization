
import streamlit as st
import pandas as pd
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="RouteRanker Dashboard",
    page_icon="🚌",
    layout="wide"
)

# Project folders
BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

# CSV loading function
def load_csv(file_path):
    if file_path.exists():
        return pd.read_csv(file_path)
    return None

# Load project reports
baseline = load_csv(REPORT_DIR / "baseline_metrics.csv")
suggestions = load_csv(REPORT_DIR / "route_optimization_suggestions.csv")
comparison = load_csv(REPORT_DIR / "optimization_impact_comparison.csv")


# GTFS FILE UPLOAD
st.sidebar.title("GTFS File Upload")

uploaded_files = st.sidebar.file_uploader(
    "Upload GTFS files",
    type=["txt", "csv"],
    accept_multiple_files=True
)

if uploaded_files:
    st.sidebar.success(
        f"{len(uploaded_files)} file(s) uploaded successfully!"
    )

    for file in uploaded_files:
        st.write(f"### Uploaded file: {file.name}")

        if file.name.endswith(".csv"):
            try:
                df = pd.read_csv(file)
                st.write("Preview of uploaded data:")
                st.table(df.head(10))
            except Exception as e:
                st.error(f"Could not read {file.name}: {e}")

        elif file.name.endswith(".txt"):
            st.info(f"{file.name} uploaded successfully.")


# NAVIGATION
st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select a section",
    ["Overview", "Route Suggestions", "Optimization Comparison"]
)


# OVERVIEW PAGE
if page == "Overview":

    st.header("Project Overview")

    if baseline is not None:

        st.write("### Baseline Statistics")

        metrics = dict(
            zip(baseline["metric"], baseline["baseline_value"])
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Routes", f'{int(metrics["total_routes"]):,}')
        col2.metric("Scheduled Trips", f'{int(metrics["total_scheduled_trips"]):,}')
        col3.metric("Total Stop Events", f'{int(metrics["total_stop_events"]):,}')

        col4, col5, col6 = st.columns(3)

        col4.metric("High Activity Routes", f'{int(metrics["high_activity_routes"]):,}')
        col5.metric("Medium Activity Routes", f'{int(metrics["medium_activity_routes"]):,}')
        col6.metric("Low Activity Routes", f'{int(metrics["low_activity_routes"]):,}')

    else:
        st.warning("Baseline metrics file not found.")

    st.write("### Project Modules")

    st.markdown("""
    - Data Collection
    - Feature Engineering
    - Exploratory Data Analysis
    - K-Means Clustering
    - DBSCAN Clustering
    - Route Optimization Suggestions
    """)


# ROUTE SUGGESTIONS PAGE
elif page == "Route Suggestions":

    st.header("Route Optimization Suggestions")

    if suggestions is not None:
        st.dataframe(suggestions, width="stretch")
    else:
        st.warning("Route suggestions file not found.")


# OPTIMIZATION COMPARISON PAGE
elif page == "Optimization Comparison":

    st.header("Baseline vs Proposed Scenario")

    if comparison is not None:
        st.dataframe(comparison, width="stretch")
    else:
        st.warning("Optimization comparison file not found.")
