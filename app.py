from __future__ import annotations

import warnings
from pathlib import Path

import folium
import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from sklearn.exceptions import InconsistentVersionWarning
from streamlit_folium import st_folium
from streamlit_searchbox import st_searchbox

warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

BASE_DIR = Path(__file__).resolve().parent

CLUSTERS = {
    0: {"label": "Underutilized", "color": "#F59E0B", "desc": "Low demand — reduce or merge trips"},
    1: {"label": "Overcrowded", "color": "#EF4444", "desc": "High load — add buses or frequency"},
    2: {"label": "Balanced", "color": "#10B981", "desc": "Optimal — no schedule change needed"},
}

POPULAR_INDIA_PLACES = [
    ("Rajiv Chowk, New Delhi", {"lat": 28.6328, "lon": 77.2197, "label": "Rajiv Chowk, New Delhi"}),
    ("Hauz Khas, New Delhi", {"lat": 28.5494, "lon": 77.2001, "label": "Hauz Khas, New Delhi"}),
    ("Chennai Central, Chennai", {"lat": 13.0827, "lon": 80.2707, "label": "Chennai Central, Chennai"}),
    ("T. Nagar, Chennai", {"lat": 13.0418, "lon": 80.2341, "label": "T. Nagar, Chennai"}),
    ("CSMT, Mumbai", {"lat": 18.9398, "lon": 72.8355, "label": "CSMT, Mumbai"}),
    ("Bandra Kurla Complex, Mumbai", {"lat": 19.0653, "lon": 72.8676, "label": "Bandra Kurla Complex, Mumbai"}),
    ("HITEC City, Hyderabad", {"lat": 17.4435, "lon": 78.3772, "label": "HITEC City, Hyderabad"}),
    ("Secunderabad Junction, Hyderabad", {"lat": 17.4344, "lon": 78.5013, "label": "Secunderabad Junction, Hyderabad"}),
]

OSRM_URL = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
PHOTON_URL = "https://photon.komoot.io/api/"
PEARL = "#F1F5F9"
RAW_FEATURES = ["passengers", "trip_frequency", "total_stops"]
SCALED_FEATURES = ["passengers_scaled", "trip_freq_scaled", "stops_scaled"]
BULK_COLUMNS = ["route_id", "passengers", "trip_frequency", "total_stops"]
LABEL_BY_ID = {cluster_id: meta["label"] for cluster_id, meta in CLUSTERS.items()}


def get_optimization_action(cluster, trip_freq_scaled):
    if cluster == 1:
        return (
            "Passenger demand exceeds current capacity. Recommend increasing trip frequency during peak hours."
            if trip_freq_scaled < 0
            else "Heavy traffic detected. Consider deploying higher-capacity buses or introducing a parallel relief route."
        )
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


def search_india_places(query: str) -> list[tuple[str, dict]]:
    if not query or len(query.strip()) < 2:
        return POPULAR_INDIA_PLACES

    headers = {"User-Agent": "RouteRankerApp/1.0 (student-project)"}
    results = []
    seen = set()

    try:
        resp = requests.get(
            PHOTON_URL,
            params={
                "q": query.strip(),
                "limit": 8,
                "lat": 20.5937,
                "lon": 78.9629,
                "lang": "en",
            },
            headers=headers,
            timeout=5,
        )
        if resp.status_code == 200:
            for f in resp.json().get("features", []):
                props = f.get("properties", {})
                if props.get("countrycode") != "IN" and props.get("country") != "India":
                    continue
                coords = f.get("geometry", {}).get("coordinates", [])
                if len(coords) != 2:
                    continue
                parts = [
                    props.get("name"),
                    props.get("city") or props.get("county") or props.get("district"),
                    props.get("state"),
                ]
                label = ", ".join(dict.fromkeys(p for p in parts if p))
                if label and label not in seen:
                    seen.add(label)
                    results.append(
                        (
                            label,
                            {"lat": float(coords[1]), "lon": float(coords[0]), "label": label},
                        )
                    )
    except Exception:
        pass

    if results:
        return results

    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query.strip(),
                "format": "json",
                "countrycodes": "in",
                "limit": 6,
            },
            headers=headers,
            timeout=5,
        )
        if resp.status_code == 200:
            for item in resp.json():
                label = item.get("display_name", "")
                if label and label not in seen:
                    seen.add(label)
                    results.append(
                        (
                            label,
                            {"lat": float(item["lat"]), "lon": float(item["lon"]), "label": label},
                        )
                    )
    except Exception:
        pass

    return results


def driving_paths(start: dict, end: dict):
    url = OSRM_URL.format(
        lon1=start["lon"],
        lat1=start["lat"],
        lon2=end["lon"],
        lat2=end["lat"],
    )
    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson", "alternatives": "true"},
            timeout=6,
        )
        response.raise_for_status()
        raw_routes = response.json().get("routes", [])[:3]
        routes = []
        for idx, route in enumerate(raw_routes):
            coordinates = route["geometry"]["coordinates"]
            if len(coordinates) < 2:
                continue
            routes.append(
                {
                    "name": "Primary Route" if idx == 0 else f"Relief Route {idx}",
                    "path": [[lat, lon] for lon, lat in coordinates],
                    "distance_km": round(float(route.get("distance", 0)) / 1000.0, 1),
                    "duration_min": max(1, round(float(route.get("duration", 0)) / 60.0)),
                }
            )
        if not routes:
            raise ValueError("OSRM returned no routes")
        return routes, False
    except (requests.RequestException, KeyError, IndexError, ValueError, TypeError):
        return [
            {
                "name": "Direct Corridor",
                "path": [[start["lat"], start["lon"]], [end["lat"], end["lon"]]],
                "distance_km": None,
                "duration_min": None,
            }
        ], True


def score_route(passengers: float, trip_frequency: float, total_stops: float):
    raw = pd.DataFrame(
        [[passengers, trip_frequency, total_stops]],
        columns=RAW_FEATURES,
    )
    scaled = load_scaler().transform(raw)
    features = pd.DataFrame(scaled, columns=SCALED_FEATURES)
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


def generate_optimization_plan(
    passengers: int,
    trip_frequency: int,
    total_stops: int,
    current_cluster: int,
    alt_count: int,
) -> dict:
    if current_cluster == 2:
        return {
            "target_freq": trip_frequency,
            "target_stops": total_stops,
            "found_exact": True,
            "steps": [
                "Maintain the current dispatch frequency and stop spacing.",
                "Monitor peak-hour boarding spikes (8–10 AM & 5–8 PM) to keep the corridor balanced.",
            ],
        }

    freq_grid = sorted(
        set(
            [1, 5, 10, 15, 20, 30, 45, 60, 80, 100, 120, 150, 180]
            + [max(1, int(trip_frequency * f)) for f in (0.3, 0.5, 0.7, 0.85, 1.15, 1.3, 1.5, 2.0)]
        )
    )
    stop_grid = sorted(
        set(
            [6, 10, 15, 20, 25, 30, 36, 42, 50]
            + [max(2, total_stops + d) for d in (-10, -6, -3, 0, 3, 6, 10, 15)]
        )
    )

    candidates = pd.DataFrame(
        [(passengers, f, s) for f in freq_grid for s in stop_grid],
        columns=RAW_FEATURES,
    )
    scaled = load_scaler().transform(candidates)
    features = pd.DataFrame(scaled, columns=SCALED_FEATURES)
    preds = load_model().predict(features)

    balanced_mask = preds == 2
    if np.any(balanced_mask):
        valid = candidates.loc[balanced_mask].copy()
        valid["dist"] = (
            ((valid["trip_frequency"] - trip_frequency) / max(10, trip_frequency)) ** 2
            + ((valid["total_stops"] - total_stops) / max(10, total_stops)) ** 2
        )
        best = valid.sort_values("dist").iloc[0]
        target_freq = int(best["trip_frequency"])
        target_stops = int(best["total_stops"])
        found_exact = True
    else:
        found_exact = False
        if current_cluster == 1:
            target_freq = max(1, int(round(trip_frequency * 0.75)))
            target_stops = max(6, total_stops + 6)
        else:
            target_freq = max(1, int(round(trip_frequency * 0.6)))
            target_stops = max(6, total_stops + 8)

    steps = []
    if current_cluster == 1:
        if found_exact:
            steps.append(
                f"Adjust dispatch schedule toward **{target_freq} trips** and **{target_stops} stops** to shift this corridor into the Balanced zone."
            )
        else:
            steps.append(
                "Demand is too high for a single corridor — split load by introducing a parallel express or relief service."
            )
        steps.append("Deploy higher-capacity articulated or AC buses during peak hours.")
        if alt_count > 0:
            steps.append(
                f"Use the **{alt_count} dashed relief route(s)** shown on the map to divert overflow traffic."
            )
    else:
        if found_exact:
            steps.append(
                f"Rebalance operations toward **{target_freq} trips** and **{target_stops} stops** (e.g., by merging adjacent low-demand stops)."
            )
        else:
            steps.append(
                f"Trim trip frequency by ~30–40% (around **{target_freq} trips**) to cut operating cost."
            )
        steps.append("Switch to smaller feeder buses or merge this line with a nearby high-demand corridor.")
        if alt_count > 0:
            steps.append("Evaluate the alternative corridor(s) on the map for better stop coverage.")

    return {
        "target_freq": target_freq,
        "target_stops": target_stops,
        "found_exact": found_exact,
        "steps": steps,
    }


def build_map(routes: list[dict], primary_color: str, start_name: str, end_name: str) -> folium.Map:
    primary_path = routes[0]["path"]
    route_map = folium.Map(
        location=primary_path[len(primary_path) // 2],
        zoom_start=12,
        tiles="OpenStreetMap",
        attribution_control=False,
    )

    alt_colors = ["#38BDF8", "#A78BFA"]
    all_points = []

    for idx in range(len(routes) - 1, -1, -1):
        route = routes[idx]
        path = route["path"]
        all_points.extend(path)
        if route["distance_km"] is not None:
            tip = f"{route['name']} · {route['distance_km']} km · ~{route['duration_min']} min"
        else:
            tip = route["name"]

        if idx == 0:
            folium.PolyLine(
                path,
                color=primary_color,
                weight=6,
                opacity=0.95,
                tooltip=tip,
            ).add_to(route_map)
        else:
            folium.PolyLine(
                path,
                color=alt_colors[(idx - 1) % len(alt_colors)],
                weight=4,
                opacity=0.8,
                dash_array="8, 8",
                tooltip=tip,
            ).add_to(route_map)

    folium.CircleMarker(
        primary_path[0],
        radius=8,
        color=primary_color,
        fill=True,
        fill_color=primary_color,
        fill_opacity=1,
        popup=folium.Popup(start_name, max_width=280),
        tooltip="Start",
    ).add_to(route_map)
    folium.CircleMarker(
        primary_path[-1],
        radius=8,
        color="#07181C",
        fill=True,
        fill_color="#B4F82A",
        fill_opacity=1,
        popup=folium.Popup(end_name, max_width=280),
        tooltip="End",
    ).add_to(route_map)

    route_map.fit_bounds(all_points, padding=(28, 28))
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
        height=240,
        margin=dict(l=24, r=24, t=48, b=8),
        font={"color": "#F1F5F9"},
    )
    return figure


def inject_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&display=swap');

        .stApp {
            background-color: #07181C;
        }
        section[data-testid="stSidebar"] {
            background-color: #0E262C;
        }
        .rr-hero-title {
            font-family: 'Orbitron', sans-serif !important;
            font-size: 3.1rem !important;
            font-weight: 900 !important;
            color: #B4F82A !important;
            letter-spacing: 2.5px !important;
            text-shadow: 0 0 18px rgba(180, 248, 42, 0.45);
            margin: 0 0 6px 0 !important;
            padding: 0 !important;
            line-height: 1.1 !important;
        }
        .rr-sidebar-brand-wrap {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 8px;
        }
        .rr-sidebar-icon {
            font-size: 2.2rem;
            line-height: 1;
        }
        .rr-sidebar-brand {
            font-family: 'Orbitron', sans-serif !important;
            font-size: 1.55rem !important;
            font-weight: 900 !important;
            color: #B4F82A !important;
            letter-spacing: 1.5px !important;
            text-shadow: 0 0 14px rgba(180, 248, 42, 0.4);
            line-height: 1.1;
        }
        .rr-sidebar-tagline {
            color: #CBD5E1;
            font-size: 0.86rem;
            line-height: 1.45;
            margin-bottom: 4px;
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
        .rr-legend-item {
            background: #07181C;
            border-radius: 10px;
            padding: 10px 12px;
            margin-bottom: 8px;
        }
        .rr-legend-title {
            font-weight: 600;
            font-size: 0.92rem;
            color: #F1F5F9;
        }
        .rr-legend-desc {
            font-size: 0.78rem;
            color: #94A3B8;
            margin-top: 2px;
        }
        .rr-plan-box {
            background: #07181C;
            border: 1px solid rgba(180, 248, 42, 0.22);
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 12px;
        }
        .rr-plan-box h4 {
            margin: 0 0 8px 0;
            color: #B4F82A;
            font-size: 0.98rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            "<div class='rr-sidebar-brand-wrap'>"
            "<span class='rr-sidebar-icon'>🚌</span>"
            "<span class='rr-sidebar-brand'>RouteRanker</span>"
            "</div>"
            "<div class='rr-sidebar-tagline'>"
            "Plan smarter city transit corridors, spot bottlenecks early, and balance bus schedules in seconds."
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown("---")
        st.markdown("#### Route Status Guide")
        for cluster_id in (1, 2, 0):
            meta = CLUSTERS[cluster_id]
            st.markdown(
                f"<div class='rr-legend-item' style='border-left: 3px solid {meta['color']};'>"
                f"<div class='rr-legend-title'>{meta['label']}</div>"
                f"<div class='rr-legend-desc'>{meta['desc']}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )


def render_simulator() -> None:
    left, right = st.columns([0.92, 1.15], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Corridor")
            start_place = st_searchbox(
                search_india_places,
                key="start_location_box",
                placeholder="Origin City...",
                label="Start Location",
            )
            end_place = st_searchbox(
                search_india_places,
                key="end_location_box",
                placeholder="Destination City...",
                label="End Location",
            )
            passengers = st.number_input("Passengers", min_value=0, value=4500, step=50)
            trip_frequency = st.number_input("Trip Frequency", min_value=0, value=45, step=1)
            total_stops = st.number_input("Total Stops", min_value=0, value=18, step=1)
            analyze = st.button("Analyze Route", type="primary", use_container_width=True)

    if analyze:
        if not start_place or not end_place:
            st.session_state.analysis = {
                "error": "Please search and select both Start and End locations from the dropdown."
            }
        else:
            with st.spinner("Scoring the route, finding relief corridors, and building optimization plan..."):
                res = analyze_corridor(
                    start_place,
                    end_place,
                    int(passengers),
                    int(trip_frequency),
                    int(total_stops),
                )
                st.session_state.analysis = res
                st.session_state.session_routes.append(
                    {
                        "Route": f"{start_place['label'].split(',')[0]} → {end_place['label'].split(',')[0]}",
                        "Passengers": int(passengers),
                        "Trip Frequency": int(trip_frequency),
                        "Total Stops": int(total_stops),
                        "Predicted_Cluster": res["cluster"],
                        "Status": res["label"],
                        "Suggested Frequency": res["plan"]["target_freq"],
                        "Suggested Stops": res["plan"]["target_stops"],
                        "Recommended Action": res["action"],
                    }
                )

    with right:
        result = st.session_state.get("analysis")
        if not result:
            with st.container(border=True):
                st.markdown("#### Route preview")
                st.caption("Select Start & End locations, then click Analyze Route.")
            return
        if result.get("error"):
            st.error(result["error"])
            return
        render_result(result)


def analyze_corridor(start: dict, end: dict, passengers: int, trip_frequency: int, total_stops: int):
    score = score_route(passengers, trip_frequency, total_stops)
    routes, used_fallback = driving_paths(start, end)
    plan = generate_optimization_plan(
        passengers,
        trip_frequency,
        total_stops,
        score["cluster"],
        max(0, len(routes) - 1),
    )
    meta = CLUSTERS.get(score["cluster"], CLUSTERS[2])
    return {
        "error": None,
        "routes": routes,
        "used_fallback": used_fallback,
        "color": meta["color"],
        "label": meta["label"],
        "start_name": start["label"],
        "end_name": end["label"],
        "current_freq": trip_frequency,
        "current_stops": total_stops,
        "plan": plan,
        **score,
    }


def render_result(result: dict) -> None:
    meta_color = result["color"]
    plan = result["plan"]
    with st.container(border=True):
        st.markdown(
            f"<div class='rr-banner' style='border-left: 4px solid {meta_color};'>"
            f"<h3 style='color:{meta_color};'>{result['label']}</h3>"
            f"<p>{result['action']}</p></div>",
            unsafe_allow_html=True,
        )
        route_map = build_map(
            result["routes"],
            meta_color,
            result["start_name"],
            result["end_name"],
        )
        st_folium(route_map, height=430, use_container_width=True, returned_objects=[])

        if result["used_fallback"]:
            st.caption("Routing service did not respond in time. Showing direct corridor line.")
        else:
            route_chips = []
            for r in result["routes"]:
                if r["distance_km"] is not None:
                    route_chips.append(f"**{r['name']}:** {r['distance_km']} km (~{r['duration_min']} min)")
            st.caption(" · ".join(route_chips))

        st.markdown("<div class='rr-plan-box'><h4>Recommended Optimization Plan</h4></div>", unsafe_allow_html=True)
        m1, m2 = st.columns(2)
        freq_delta = plan["target_freq"] - result["current_freq"]
        stops_delta = plan["target_stops"] - result["current_stops"]
        m1.metric(
            "Suggested Trip Frequency",
            f"{plan['target_freq']}",
            delta=f"{freq_delta:+d} vs current" if freq_delta != 0 else "Optimal",
        )
        m2.metric(
            "Suggested Total Stops",
            f"{plan['target_stops']}",
            delta=f"{stops_delta:+d} vs current" if stops_delta != 0 else "Optimal",
        )
        for step in plan["steps"]:
            st.markdown(f"- {step}")

        st.plotly_chart(
            confidence_gauge(result["cluster"], result["confidence"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )


def apply_chart_theme(fig: go.Figure, height: int = 400, axes: bool = True) -> go.Figure:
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


def score_uploaded_routes(frame: pd.DataFrame) -> pd.DataFrame:
    scored = frame.copy()
    features, clusters = _scaled_features(scored)
    scored["Predicted_Cluster"] = clusters
    scored["Status"] = [LABEL_BY_ID[cluster] for cluster in clusters]
    scored["Recommended Action"] = [
        get_optimization_action(cluster, float(freq))
        for cluster, freq in zip(clusters, features["trip_freq_scaled"])
    ]
    return scored


@st.cache_data(show_spinner=False)
def sample_csv_bytes() -> bytes:
    sample = pd.DataFrame(
        [
            {"route_id": "DEL-101", "passengers": 5000, "trip_frequency": 145, "total_stops": 24},
            {"route_id": "DEL-204", "passengers": 4200, "trip_frequency": 130, "total_stops": 20},
            {"route_id": "MUM-305", "passengers": 650, "trip_frequency": 10, "total_stops": 36},
            {"route_id": "HYD-112", "passengers": 900, "trip_frequency": 18, "total_stops": 32},
            {"route_id": "CHE-408", "passengers": 1200, "trip_frequency": 25, "total_stops": 30},
            {"route_id": "BLR-509", "passengers": 45, "trip_frequency": 2, "total_stops": 6},
            {"route_id": "PUN-210", "passengers": 120, "trip_frequency": 4, "total_stops": 10},
            {"route_id": "JAI-088", "passengers": 80, "trip_frequency": 3, "total_stops": 8},
        ]
    )
    return sample.to_csv(index=False).encode("utf-8")


def kpi_card(label: str, value: str, color: str) -> str:
    return (
        "<div class='rr-kpi'>"
        f"<p>{label}</p>"
        f"<strong style='color:{color}'>{value}</strong>"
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
            hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(title="Simulated Routes Status Split", showlegend=True)
    return apply_chart_theme(fig, height=380, axes=False)


def session_scatter(frame: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    hover = "Route: %{customdata[0]}<br>Stops: %{customdata[1]}<extra></extra>"
    for cluster_id, meta in CLUSTERS.items():
        part = frame.loc[frame["Predicted_Cluster"] == cluster_id]
        if part.empty:
            continue
        custom = part.loc[:, ["Route", "Total Stops"]].fillna("")
        fig.add_trace(
            go.Scatter(
                x=part["Passengers"],
                y=part["Trip Frequency"],
                mode="markers",
                name=meta["label"],
                marker=dict(color=meta["color"], size=12, line=dict(color="#07181C", width=1)),
                customdata=custom.to_numpy(),
                hovertemplate=hover,
            )
        )
    fig.update_layout(
        title="Passengers vs Trip Frequency (Simulated Routes)",
        xaxis_title="Passengers",
        yaxis_title="Trip Frequency",
    )
    return apply_chart_theme(fig, height=400)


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
                "Needs Capacity Increase (Overcrowded)",
                "Cost Optimization (Underutilized)",
            ],
            "Current": [total, balanced, overcrowded, underutilized],
            "Post-Optimization": [total, total, 0, 0],
        }
    )


def impact_bars(summary: pd.DataFrame) -> go.Figure:
    labels = ["Total routes", "Balanced", "Overcrowded", "Underutilized"]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Current",
            x=labels,
            y=summary["Current"],
            marker_color="#94A3B8",
            hovertemplate="%{x}<br>Current: %{y:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Post-Optimization",
            x=labels,
            y=summary["Post-Optimization"],
            marker_color="#B4F82A",
            hovertemplate="%{x}<br>Post-Optimization: %{y:,}<extra></extra>",
        )
    )
    fig = apply_chart_theme(fig, height=380)
    fig.update_layout(
        title=dict(text="Before vs After Optimization", y=0.96, x=0.0, xanchor="left"),
        barmode="group",
        yaxis_title="Routes",
        margin=dict(t=95, b=40, l=40, r=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1),
    )
    return fig


def render_session_analytics() -> None:
    records = st.session_state.get("session_routes", [])
    if not records:
        with st.container(border=True):
            st.markdown("#### No simulated routes yet")
            st.caption(
                "Analyze corridors in **Live Route Simulator** to compare them here side-by-side. "
                "(For batch files, use **Bulk CSV Optimizer** directly.)"
            )
        return

    df = pd.DataFrame(records)

    head_left, head_right = st.columns([3, 1])
    with head_left:
        st.caption("Live comparison of every corridor you analyzed in Live Route Simulator during this session.")
    with head_right:
        if st.button("Clear Session History", use_container_width=True):
            st.session_state.session_routes = []
            st.rerun()

    counts = df["Predicted_Cluster"].value_counts()
    cards = st.columns(4, gap="medium")
    metrics = [
        ("Routes Simulated", f"{len(df):,}", PEARL),
        ("Overcrowded", f"{int(counts.get(1, 0)):,}", CLUSTERS[1]["color"]),
        ("Balanced", f"{int(counts.get(2, 0)):,}", CLUSTERS[2]["color"]),
        ("Underutilized", f"{int(counts.get(0, 0)):,}", CLUSTERS[0]["color"]),
    ]
    for column, (label, value, color) in zip(cards, metrics):
        column.markdown(kpi_card(label, value, color), unsafe_allow_html=True)

    st.markdown("")
    col1, col2 = st.columns([0.95, 1.25], gap="large")
    with col1:
        st.plotly_chart(
            cluster_donut(df),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    with col2:
        st.plotly_chart(
            impact_bars(impact_summary(df)),
            use_container_width=True,
            config={"displayModeBar": False},
        )

    st.plotly_chart(
        session_scatter(df),
        use_container_width=True,
        config={"displayModeBar": False},
    )

    st.markdown("#### Simulated Routes Comparison")
    display_cols = [
        "Route",
        "Passengers",
        "Trip Frequency",
        "Total Stops",
        "Status",
        "Suggested Frequency",
        "Suggested Stops",
        "Recommended Action",
    ]
    st.dataframe(df.loc[:, display_cols], hide_index=True, use_container_width=True)


def render_bulk() -> None:
    st.caption("Upload a route CSV to evaluate all corridors at once and download actionable recommendations.")
    control_left, control_right = st.columns([1, 1], gap="large")
    with control_left:
        st.download_button(
            "Download Sample CSV",
            data=sample_csv_bytes(),
            file_name="routeranker_sample_routes.csv",
            mime="text/csv",
            key="download_sample_csv",
        )
        st.caption("Required columns: route_id, passengers, trip_frequency, total_stops.")
    with control_right:
        uploaded = st.file_uploader("Upload Route CSV", type=["csv"], key="bulk_csv")

    if uploaded is None:
        st.info("Upload a CSV file to generate the optimization report.")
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

    counts = scored["Predicted_Cluster"].value_counts()
    cards = st.columns(4, gap="medium")
    metrics = [
        ("Total Routes", f"{len(scored):,}", PEARL),
        ("Overcrowded", f"{int(counts.get(1, 0)):,}", CLUSTERS[1]["color"]),
        ("Balanced", f"{int(counts.get(2, 0)):,}", CLUSTERS[2]["color"]),
        ("Underutilized", f"{int(counts.get(0, 0)):,}", CLUSTERS[0]["color"]),
    ]
    for column, (label, value, color) in zip(cards, metrics):
        column.markdown(kpi_card(label, value, color), unsafe_allow_html=True)

    st.markdown("")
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

    rename_map = {
        "route_id": "Route ID",
        "passengers": "Passengers",
        "trip_frequency": "Trip Frequency",
        "total_stops": "Total Stops",
    }
    clean_df = scored.drop(columns=["Predicted_Cluster"]).rename(columns=rename_map)

    st.markdown("#### Optimized Route Plan")
    status_options = [CLUSTERS[i]["label"] for i in (1, 2, 0)]
    selected_statuses = st.multiselect(
        "Filter by Status",
        options=status_options,
        default=status_options,
        key="bulk_status_filter",
    )
    filtered_results = clean_df.loc[clean_df["Status"].isin(selected_statuses)]
    st.dataframe(filtered_results, hide_index=True, use_container_width=True)

    st.download_button(
        "Download Optimized CSV",
        data=filtered_results.to_csv(index=False).encode("utf-8"),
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
    if "session_routes" not in st.session_state:
        st.session_state.session_routes = []

    inject_css()
    render_sidebar()

    st.markdown("<h1 class='rr-hero-title'>RouteRanker</h1>", unsafe_allow_html=True)
    st.caption("Score a corridor, compare simulated routes, or optimize a batch of routes.")

    simulator, analytics, bulk = st.tabs(
        ["Live Route Simulator", "Session Analytics", "Bulk CSV Optimizer"]
    )
    with simulator:
        render_simulator()
    with analytics:
        render_session_analytics()
    with bulk:
        render_bulk()


if __name__ == "__main__":
    main()