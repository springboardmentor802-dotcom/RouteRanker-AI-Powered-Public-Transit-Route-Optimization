"""RouteRanker — score a corridor, review the network, or optimize a route CSV."""

from __future__ import annotations

import warnings
from pathlib import Path

import folium
import joblib
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from geopy.geocoders import Nominatim
from sklearn.exceptions import InconsistentVersionWarning
from streamlit_folium import st_folium

warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

BASE_DIR = Path(__file__).resolve().parent

CLUSTERS = {
    0: {"label": "Underutilized", "color": "#F59E0B"},
    1: {"label": "Overcrowded", "color": "#EF4444"},
    2: {"label": "Balanced", "color": "#10B981"},
}

OSRM_URL = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
PEARL = "#F1F5F9"
RAW_FEATURES = ["passengers", "trip_frequency", "total_stops"]
SCALED_FEATURES = ["passengers_scaled", "trip_freq_scaled", "stops_scaled"]
BULK_COLUMNS = ["route_id", "passengers", "trip_frequency", "total_stops"]
LABEL_BY_ID = {cluster_id: meta["label"] for cluster_id, meta in CLUSTERS.items()}


def get_optimization_action(cluster, trip_freq_scaled):
    if cluster == 1:
        return "Passenger demand exceeds current capacity. Recommend increasing trip frequency during peak hours." if trip_freq_scaled < 0 else "Heavy traffic detected. Consider deploying higher-capacity buses or introducing a parallel relief route."
    elif cluster == 0:
        return "Low ridership observed. Suggest evaluating for schedule reduction or merging with adjacent lines to optimize costs."
    else:
        return "Route is operating at optimal capacity. No immediate schedule adjustments required."


@st.cache_resource
def load_scaler():
    return joblib.load(BASE_DIR / "scaler.joblib")


@st.cache_resource
def load_model():
    return joblib.load(BASE_DIR / "xgb_model.joblib")


@st.cache_data
def load_route_data():
    return pd.read_csv(BASE_DIR / "master_route_data.csv")


@st.cache_data(show_spinner=False)
def geocode_location(query: str):
    geolocator = Nominatim(user_agent="routeranker_streamlit_app")
    location = geolocator.geocode(query, timeout=10)
    if location is None:
        return None
    return {
        "lat": float(location.latitude),
        "lon": float(location.longitude),
        "label": location.address,
    }


def driving_path(start: dict, end: dict):
    """Road geometry from the public OSRM API, or a straight line if it fails."""
    url = OSRM_URL.format(
        lon1=start["lon"],
        lat1=start["lat"],
        lon2=end["lon"],
        lat2=end["lat"],
    )
    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            timeout=5,
        )
        response.raise_for_status()
        coordinates = response.json()["routes"][0]["geometry"]["coordinates"]
        if len(coordinates) < 2:
            raise ValueError("OSRM returned an empty path")
        return [[lat, lon] for lon, lat in coordinates], False
    except (requests.RequestException, KeyError, IndexError, ValueError, TypeError):
        return [[start["lat"], start["lon"]], [end["lat"], end["lon"]]], True


def score_route(passengers: float, trip_frequency: float, total_stops: float):
    raw = pd.DataFrame(
        [[passengers, trip_frequency, total_stops]],
        columns=["passengers", "trip_frequency", "total_stops"],
    )
    scaled = load_scaler().transform(raw)
    features = pd.DataFrame(
        scaled,
        columns=["passengers_scaled", "trip_freq_scaled", "stops_scaled"],
    )
    model = load_model()
    cluster = int(model.predict(features)[0])
    confidence = float(model.predict_proba(features)[0][cluster]) * 100
    trip_freq_scaled = float(features.loc[0, "trip_freq_scaled"])
    return {
        "cluster": cluster,
        "confidence": confidence,
        "trip_freq_scaled": trip_freq_scaled,
        "action": get_optimization_action(cluster, trip_freq_scaled),
    }


def build_map(path, color: str, start_name: str, end_name: str) -> folium.Map:
    route_map = folium.Map(
        location=path[len(path) // 2],
        zoom_start=12,
        tiles="CartoDB dark_matter",
    )
    folium.PolyLine(path, color=color, weight=6, opacity=0.95).add_to(route_map)
    folium.CircleMarker(
        path[0],
        radius=8,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=1,
        popup=folium.Popup(start_name, max_width=280),
        tooltip="Start",
    ).add_to(route_map)
    folium.CircleMarker(
        path[-1],
        radius=8,
        color="#F1F5F9",
        fill=True,
        fill_color="#F1F5F9",
        fill_opacity=1,
        popup=folium.Popup(end_name, max_width=280),
        tooltip="End",
    ).add_to(route_map)
    route_map.fit_bounds(path, padding=(28, 28))
    return route_map


def confidence_gauge(cluster: int, confidence: float) -> go.Figure:
    meta = CLUSTERS.get(cluster, CLUSTERS[2])
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=round(confidence, 1),
            number={"suffix": "%", "font": {"color": "#F1F5F9", "size": 40}},
            title={
                "text": f"{meta['label']} · model confidence",
                "font": {"color": "#F1F5F9", "size": 16},
            },
            gauge={
                "axis": {
                    "range": [0, 100],
                    "tickcolor": "#94A3B8",
                    "tickfont": {"color": "#94A3B8"},
                },
                "bar": {"color": meta["color"], "thickness": 0.28},
                "bgcolor": "#07181C",
                "borderwidth": 0,
            },
        )
    )
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=260,
        margin=dict(l=24, r=24, t=48, b=8),
        font={"color": "#F1F5F9"},
    )
    return figure


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #07181C;
        }
        section[data-testid="stSidebar"] {
            background-color: #0E262C;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #0E262C;
            border: 1px solid rgba(180, 248, 42, 0.16);
            border-radius: 14px;
        }
        .stButton > button {
            background-color: #B4F82A;
            color: #07181C;
            border: none;
            font-weight: 700;
        }
        .stButton > button:hover {
            background-color: #c8ff55;
            color: #07181C;
            border: none;
        }
        .stButton > button:focus,
        .stDownloadButton > button:focus {
            color: #07181C;
            box-shadow: 0 0 0 0.2rem rgba(180, 248, 42, 0.35);
        }
        .stDownloadButton > button {
            background-color: #B4F82A;
            color: #07181C;
            border: none;
            font-weight: 700;
        }
        .stDownloadButton > button:hover {
            background-color: #c8ff55;
            color: #07181C;
            border: none;
        }
        .rr-kpi {
            background: #0E262C;
            border: 1px solid rgba(180, 248, 42, 0.16);
            border-radius: 14px;
            padding: 14px 16px 12px 16px;
        }
        .rr-kpi p {
            margin: 0;
            color: #94A3B8;
            font-size: 0.85rem;
        }
        .rr-kpi strong {
            display: block;
            margin-top: 4px;
            font-size: 1.6rem;
            line-height: 1.2;
        }
        .rr-banner {
            background: #07181C;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }
        .rr-banner h3 {
            margin: 0 0 6px 0;
            font-size: 1.05rem;
        }
        .rr-banner p {
            margin: 0;
            color: #F1F5F9;
            line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(route_count: int) -> None:
    with st.sidebar:
        st.markdown("## RouteRanker")
        st.caption("AI-powered public transit route optimization")
        st.markdown(f"**{route_count:,}** historical route records loaded.")
        st.markdown("---")
        st.markdown("### Cluster legend")
        for meta in CLUSTERS.values():
            st.markdown(
                f"<div style='margin: 0.35rem 0;'>"
                f"<span style='color:{meta['color']}; font-size:1.15rem;'>●</span> "
                f"{meta['label']}</div>",
                unsafe_allow_html=True,
            )


def render_simulator() -> None:
    left, right = st.columns([0.92, 1.15], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Corridor")
            start_query = st.text_input("Start Location", "Rajiv Chowk, New Delhi")
            end_query = st.text_input("End Location", "Hauz Khas, New Delhi")
            passengers = st.number_input("Passengers", min_value=0, value=4500, step=50)
            trip_frequency = st.number_input("Trip Frequency", min_value=0, value=45, step=1)
            total_stops = st.number_input("Total Stops", min_value=0, value=18, step=1)
            analyze = st.button("Analyze Route", type="primary", use_container_width=True)

    if analyze:
        if not start_query.strip() or not end_query.strip():
            st.session_state.analysis = {"error": "Enter both a start and an end location."}
        else:
            with st.spinner("Scoring the route and tracing the road path..."):
                st.session_state.analysis = analyze_corridor(
                    start_query.strip(),
                    end_query.strip(),
                    int(passengers),
                    int(trip_frequency),
                    int(total_stops),
                )

    with right:
        result = st.session_state.get("analysis")
        if not result:
            with st.container(border=True):
                st.markdown("#### Route preview")
                st.caption("Set the corridor and passenger load, then choose Analyze Route.")
            return
        if result.get("error"):
            st.error(result["error"])
            return
        render_result(result)


def analyze_corridor(start_query, end_query, passengers, trip_frequency, total_stops):
    start = geocode_location(start_query)
    end = geocode_location(end_query)
    if start is None or end is None:
        missing = "start" if start is None else "end"
        return {"error": f"Could not geocode the {missing} location. Try a more specific place name."}

    score = score_route(passengers, trip_frequency, total_stops)
    path, used_fallback = driving_path(start, end)
    meta = CLUSTERS.get(score["cluster"], CLUSTERS[2])
    return {
        "error": None,
        "path": path,
        "used_fallback": used_fallback,
        "color": meta["color"],
        "label": meta["label"],
        "start_name": start["label"],
        "end_name": end["label"],
        **score,
    }


def render_result(result: dict) -> None:
    meta_color = result["color"]
    with st.container(border=True):
        st.markdown(
            f"<div class='rr-banner' style='border-left: 4px solid {meta_color};'>"
            f"<h3 style='color:{meta_color};'>{result['label']}</h3>"
            f"<p>{result['action']}</p></div>",
            unsafe_allow_html=True,
        )
        route_map = build_map(
            result["path"],
            meta_color,
            result["start_name"],
            result["end_name"],
        )
        st_folium(route_map, height=460, use_container_width=True, returned_objects=[])
        if result["used_fallback"]:
            st.caption("Routing service did not respond in time. The map shows a straight line between the two points.")
        else:
            st.caption("Road path from the public OSRM driving profile.")
        st.plotly_chart(
            confidence_gauge(result["cluster"], result["confidence"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )


def apply_chart_theme(fig: go.Figure, height: int = 420, axes: bool = True) -> go.Figure:
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=PEARL, size=13),
        title_font=dict(color=PEARL, size=16),
        height=height,
        margin=dict(l=12, r=12, t=56, b=12),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=PEARL)),
        hoverlabel=dict(bgcolor="#0E262C", font=dict(color=PEARL), bordercolor="#0E262C"),
    )
    if axes:
        axis_style = dict(
            color=PEARL,
            gridcolor="rgba(241, 245, 249, 0.08)",
            zerolinecolor="rgba(241, 245, 249, 0.16)",
            tickfont=dict(color=PEARL),
            title_font=dict(color=PEARL),
        )
        fig.update_xaxes(**axis_style)
        fig.update_yaxes(**axis_style)
    return fig


def _scaled_features(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    raw = frame.loc[:, RAW_FEATURES].apply(pd.to_numeric, errors="coerce")
    if raw.isna().any().any():
        raise ValueError("passengers, trip_frequency, and total_stops must be numeric.")
    scaled = load_scaler().transform(raw)
    features = pd.DataFrame(scaled, columns=SCALED_FEATURES, index=frame.index)
    clusters = [int(value) for value in load_model().predict(features)]
    return features, clusters


@st.cache_data(show_spinner=False)
def with_cluster_labels(frame: pd.DataFrame) -> pd.DataFrame:
    """Score every row and attach Predicted_Cluster plus Cluster_Label."""
    scored = frame.copy()
    _, clusters = _scaled_features(scored)
    scored["Predicted_Cluster"] = clusters
    scored["Cluster_Label"] = [LABEL_BY_ID[cluster] for cluster in clusters]
    return scored


def score_uploaded_routes(frame: pd.DataFrame) -> pd.DataFrame:
    scored = frame.copy()
    features, clusters = _scaled_features(scored)
    scored["Predicted_Cluster"] = clusters
    scored["Cluster_Label"] = [LABEL_BY_ID[cluster] for cluster in clusters]
    scored["Optimization_Action"] = [
        get_optimization_action(cluster, float(freq))
        for cluster, freq in zip(clusters, features["trip_freq_scaled"])
    ]
    return scored


@st.cache_data(show_spinner=False)
def sample_csv_bytes() -> bytes:
    columns = BULK_COLUMNS
    sample = load_route_data().loc[
        [0, 1, 2, 8, 9, 10, 144, 145],
        columns,
    ]
    return sample.to_csv(index=False).encode("utf-8")


def kpi_card(label: str, value: int, color: str) -> str:
    return (
        "<div class='rr-kpi'>"
        f"<p>{label}</p>"
        f"<strong style='color:{color}'>{value:,}</strong>"
        "</div>"
    )


def cluster_donut(frame: pd.DataFrame) -> go.Figure:
    counts = frame["Predicted_Cluster"].value_counts()
    order = [cluster_id for cluster_id in CLUSTERS if counts.get(cluster_id, 0) > 0]
    fig = go.Figure(
        go.Pie(
            labels=[CLUSTERS[cluster_id]["label"] for cluster_id in order],
            values=[int(counts[cluster_id]) for cluster_id in order],
            hole=0.62,
            sort=False,
            marker=dict(
                colors=[CLUSTERS[cluster_id]["color"] for cluster_id in order],
                line=dict(color="#07181C", width=2),
            ),
            textfont=dict(color=PEARL),
            hovertemplate="%{label}: %{value:,}<extra></extra>",
        )
    )
    fig.update_layout(title="Cluster Distribution", showlegend=True)
    return apply_chart_theme(fig, height=380, axes=False)


def passenger_scatter(frame: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    hover = (
        "route_id: %{customdata[0]}<br>"
        "route_long_name: %{customdata[1]}<br>"
        "hour: %{customdata[2]}<br>"
        "total_stops: %{customdata[3]}<extra></extra>"
    )
    for cluster_id, meta in CLUSTERS.items():
        part = frame.loc[frame["Predicted_Cluster"] == cluster_id]
        if part.empty:
            continue
        custom = part.loc[:, ["route_id", "route_long_name", "hour", "total_stops"]].fillna("")
        fig.add_trace(
            go.Scattergl(
                x=part["passengers"],
                y=part["trip_frequency"],
                mode="markers",
                name=meta["label"],
                marker=dict(color=meta["color"], size=7, opacity=0.72),
                customdata=custom.to_numpy(),
                hovertemplate=hover,
            )
        )
    fig.update_layout(
        title="Passengers vs Trip Frequency",
        xaxis_title="Passengers",
        yaxis_title="Trip frequency",
    )
    return apply_chart_theme(fig, height=460)


def hourly_demand(frame: pd.DataFrame, hour_range: tuple[int, int]) -> go.Figure:
    hours = list(range(hour_range[0], hour_range[1] + 1))
    fig = go.Figure()
    for cluster_id, meta in CLUSTERS.items():
        part = frame.loc[frame["Predicted_Cluster"] == cluster_id]
        if part.empty:
            continue
        totals = part.groupby("hour")["passengers"].sum().reindex(hours, fill_value=0)
        fig.add_trace(
            go.Scatter(
                x=totals.index,
                y=totals.values,
                mode="lines+markers",
                name=meta["label"],
                line=dict(color=meta["color"], width=3),
                marker=dict(color=meta["color"], size=7),
                hovertemplate="hour: %{x}<br>passengers: %{y:,}<extra>" + meta["label"] + "</extra>",
            )
        )
    fig.update_layout(
        title="Hourly Demand Trend",
        xaxis_title="Hour",
        yaxis_title="Passengers",
    )
    return apply_chart_theme(fig, height=420)


def render_network(routes: pd.DataFrame) -> None:
    with st.spinner("Scoring the network..."):
        scored = with_cluster_labels(routes)

    hour_floor = int(scored["hour"].min())
    hour_ceiling = int(scored["hour"].max())
    filter_left, filter_right = st.columns([1.1, 1], gap="large")
    with filter_left:
        if hour_floor == hour_ceiling:
            hour_range = (hour_floor, hour_ceiling)
            st.caption(f"Hour {hour_floor}")
        else:
            hour_range = st.slider(
                "Hour",
                min_value=hour_floor,
                max_value=hour_ceiling,
                value=(hour_floor, hour_ceiling),
                key="network_hour",
            )
    cluster_options = [CLUSTERS[cluster_id]["label"] for cluster_id in CLUSTERS]
    with filter_right:
        selected = st.multiselect(
            "Cluster",
            cluster_options,
            default=cluster_options,
            key="network_cluster",
        )

    if not selected:
        st.info("Select at least one cluster to see the network.")
        return

    filtered = scored.loc[
        scored["hour"].between(hour_range[0], hour_range[1])
        & scored["Cluster_Label"].isin(selected)
    ]
    counts = filtered["Predicted_Cluster"].value_counts()
    cards = st.columns(4, gap="medium")
    metrics = [
        ("Total Records", len(filtered), PEARL),
        ("Overcrowded", int(counts.get(1, 0)), CLUSTERS[1]["color"]),
        ("Balanced", int(counts.get(2, 0)), CLUSTERS[2]["color"]),
        ("Underutilized", int(counts.get(0, 0)), CLUSTERS[0]["color"]),
    ]
    for column, (label, value, color) in zip(cards, metrics):
        column.markdown(kpi_card(label, value, color), unsafe_allow_html=True)

    if filtered.empty:
        st.info("No records match these filters.")
        return

    st.plotly_chart(
        cluster_donut(filtered),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.plotly_chart(
        passenger_scatter(filtered),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.plotly_chart(
        hourly_demand(filtered, hour_range),
        use_container_width=True,
        config={"displayModeBar": False},
    )


def impact_summary(scored: pd.DataFrame) -> pd.DataFrame:
    total = len(scored)
    balanced = int((scored["Predicted_Cluster"] == 2).sum())
    overcrowded = int((scored["Predicted_Cluster"] == 1).sum())
    underutilized = int((scored["Predicted_Cluster"] == 0).sum())
    return pd.DataFrame(
        {
            "Metric": [
                "Total Routes Analyzed",
                "Currently Balanced (Optimal)",
                "Routes Requiring Capacity Increase (Overcrowded)",
                "Routes for Cost Optimization (Underutilized)",
            ],
            "Current State": [total, balanced, overcrowded, underutilized],
            "Projected Post-Optimization State": [total, total, 0, 0],
        }
    )


def impact_bars(summary: pd.DataFrame) -> go.Figure:
    labels = ["Total routes", "Balanced", "Overcrowded", "Underutilized"]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Current State",
            x=labels,
            y=summary["Current State"],
            marker_color="#94A3B8",
            hovertemplate="%{x}<br>Current State: %{y:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Projected Post-Optimization State",
            x=labels,
            y=summary["Projected Post-Optimization State"],
            marker_color="#B4F82A",
            hovertemplate="%{x}<br>Projected Post-Optimization State: %{y:,}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Before vs After",
        barmode="group",
        yaxis_title="Routes",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    return apply_chart_theme(fig, height=420)


def render_bulk() -> None:
    st.caption("Score a batch of routes. The projection assumes each recommended action is applied.")
    control_left, control_right = st.columns([1, 1], gap="large")
    with control_left:
        st.download_button(
            "Download Sample CSV",
            data=sample_csv_bytes(),
            file_name="routeranker_sample_routes.csv",
            mime="text/csv",
            key="download_sample_csv",
        )
        st.caption("Columns: route_id, passengers, trip_frequency, total_stops.")
    with control_right:
        uploaded = st.file_uploader("Route CSV", type=["csv"], key="bulk_csv")

    if uploaded is None:
        st.info("Upload a CSV to score every row.")
        return

    try:
        incoming = pd.read_csv(uploaded)
    except pd.errors.EmptyDataError:
        st.error("The CSV is empty.")
        return
    except pd.errors.ParserError:
        st.error("That file could not be parsed as a CSV.")
        return

    missing = [column for column in BULK_COLUMNS if column not in incoming.columns]
    if missing:
        st.error("Missing required columns: " + ", ".join(missing) + ".")
        return
    if incoming.empty:
        st.error("The CSV has no rows to score.")
        return

    numeric = incoming.loc[:, RAW_FEATURES].apply(pd.to_numeric, errors="coerce")
    invalid_rows = int(numeric.isna().any(axis=1).sum())
    if invalid_rows:
        st.error(
            f"{invalid_rows:,} row(s) have non-numeric passengers, trip_frequency, or total_stops."
        )
        return

    with st.spinner("Scoring uploaded routes..."):
        scored = score_uploaded_routes(incoming)

    summary = impact_summary(scored)
    summary_col, chart_col = st.columns([1, 1.15], gap="large")
    with summary_col:
        st.markdown("#### Impact Summary")
        st.dataframe(summary, hide_index=True, use_container_width=True)
    with chart_col:
        st.plotly_chart(
            impact_bars(summary),
            use_container_width=True,
            config={"displayModeBar": False},
        )

    display_columns = [
        column
        for column in list(incoming.columns) + ["Predicted_Cluster", "Cluster_Label", "Optimization_Action"]
        if column in scored.columns
    ]
    results = scored.loc[:, display_columns]
    st.markdown("#### Scored routes")
    st.dataframe(results, hide_index=True, use_container_width=True)
    st.download_button(
        "Download Optimized CSV",
        data=results.to_csv(index=False).encode("utf-8"),
        file_name="routeranker_optimized_routes.csv",
        mime="text/csv",
        key="download_optimized_csv",
    )


def main() -> None:
    st.set_page_config(
        page_title="RouteRanker",
        page_icon="🚌",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_css()
    routes = load_route_data()
    render_sidebar(len(routes))

    st.title("RouteRanker")
    st.caption("Score a corridor, review the network, or optimize a batch of routes.")

    simulator, analytics, bulk = st.tabs(
        ["Live Route Simulator", "Network Analytics", "Bulk CSV Optimizer"]
    )
    with simulator:
        render_simulator()
    with analytics:
        render_network(routes)
    with bulk:
        render_bulk()


if __name__ == "__main__":
    main()
