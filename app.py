from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from sklearn.cluster import DBSCAN, KMeans
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from backend.pipeline_engine import (
    MODEL_FEATURES,
    build_merge_candidates,
    build_split_candidates,
    compute_kmeans_sweep,
    compute_shap_importance,
    load_uploaded_package,
    run_dbscan_geo_stops,
    run_week6_inference,
    train_milestone3_models,
)
from pathlib import Path
from PIL import Image
import streamlit as st
_ICON_PATH = ROOT_DIR / "icon_r.ico"
try:
    _PAGE_ICON = Image.open(_ICON_PATH) if _ICON_PATH.exists() else "🚌"
except Exception:
    _PAGE_ICON = "🚌" 
st.set_page_config(
    page_title="RouteRanker | AI Transit Optimization",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)
CRIMSON = "#DC143C"
CRIMSON_HOVER = "#B91C1C"
MATTE_BLACK = "#0B0B0D"
CHARCOAL = "#141418"
CHARCOAL_CARD = "#18181E"
BORDER_DARK = "#272730"
TEXT_WHITE = "#FFFFFF"
TEXT_MUTED = "#CBD5E1"
CUSTOM_CSS = f"""
<style>
    :root {{
        color-scheme: dark !important;
    }}
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main {{
        background-color: {MATTE_BLACK} !important;
        color: {TEXT_WHITE} !important;
    }}
    [data-testid="stHeader"] {{
        background-color: {MATTE_BLACK} !important;
        border-bottom: 1px solid {BORDER_DARK};
    }}
    [data-testid="stSidebar"] {{
        background-color: {CHARCOAL} !important;
        border-right: 1px solid {BORDER_DARK} !important;
    }}
    [data-testid="stSidebar"] * {{
        color: {TEXT_WHITE} !important;
    }}
    /* Sidebar navigation radio styling */
    [data-testid="stSidebar"] div[role="radiogroup"] > label {{
        background-color: transparent !important;
        border: 1px solid transparent !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        margin-bottom: 3px !important;
        transition: all 0.15s ease-in-out;
    }}
    [data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
        background-color: #1F1F27 !important;
        border-color: {BORDER_DARK} !important;
    }}
    [data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"],
    [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
        background-color: rgba(220, 20, 60, 0.18) !important;
        border-left: 4px solid {CRIMSON} !important;
        border-color: rgba(220, 20, 60, 0.45) !important;
        font-weight: 600 !important;
    }}
    [data-testid="stSidebar"] hr {{
        border-color: {BORDER_DARK} !important;
        margin: 12px 0 !important;
    }}
    /* Crimson Buttons */
    .stButton > button, .stDownloadButton > button {{
        background-color: {CRIMSON} !important;
        color: {TEXT_WHITE} !important;
        border: 1px solid {CRIMSON} !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.1rem !important;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{
        background-color: {CRIMSON_HOVER} !important;
        border-color: {CRIMSON_HOVER} !important;
        color: {TEXT_WHITE} !important;
    }}
    /* Secondary / outline buttons inside sidebar */
    [data-testid="stSidebar"] .stButton > button {{
        background-color: #202028 !important;
        border: 1px solid {CRIMSON} !important;
        color: {TEXT_WHITE} !important;
    }}
    [data-testid="stSidebar"] .stButton > button:hover {{
        background-color: {CRIMSON} !important;
    }}
    /* Metric Cards */
    [data-testid="stMetric"] {{
        background-color: {CHARCOAL_CARD} !important;
        border: 1px solid {BORDER_DARK} !important;
        border-top: 3px solid {CRIMSON} !important;
        border-radius: 10px !important;
        padding: 14px 16px !important;
    }}
    [data-testid="stMetricLabel"] {{
        color: {TEXT_MUTED} !important;
        font-size: 0.85rem !important;
    }}
    [data-testid="stMetricValue"] {{
        color: {TEXT_WHITE} !important;
        font-weight: 700 !important;
    }}
    /* Cards, Expanders, Tabs, Inputs */
    .rr-card {{
        background-color: {CHARCOAL_CARD};
        border: 1px solid {BORDER_DARK};
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 16px;
    }}
    .rr-accent-badge {{
        display: inline-block;
        background-color: rgba(220, 20, 60, 0.16);
        color: #FF4D6D;
        border: 1px solid rgba(220, 20, 60, 0.45);
        border-radius: 999px;
        padding: 3px 12px;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.03em;
    }}
    [data-testid="stTabs"] button[role="tab"] {{
        color: {TEXT_MUTED} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        color: {TEXT_WHITE} !important;
        border-bottom-color: {CRIMSON} !important;
    }}
    [data-testid="stFileUploader"] {{
        background-color: {CHARCOAL_CARD} !important;
        border: 1px dashed {CRIMSON} !important;
        border-radius: 10px !important;
        padding: 10px !important;
    }}
    h1, h2, h3, h4, p, label, span {{
        color: {TEXT_WHITE};
    }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
CHART_COLORS = [CRIMSON, "#38BDF8", "#F59E0B", "#10B981", "#A855F7", "#FB7185", "#94A3B8"]
def style_fig(fig: go.Figure, title: str | None = None, height: int = 440) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=MATTE_BLACK,
        plot_bgcolor=CHARCOAL,
        font=dict(color=TEXT_WHITE),
        title=title if title else fig.layout.title.text,
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(bgcolor="rgba(20,20,24,0.8)", bordercolor=BORDER_DARK, borderwidth=1),
    )
    fig.update_xaxes(gridcolor=BORDER_DARK, zerolinecolor=BORDER_DARK)
    fig.update_yaxes(gridcolor=BORDER_DARK, zerolinecolor=BORDER_DARK)
    return fig
def show_table_with_download(df: pd.DataFrame, filename: str, label: str = "Download CSV", height: int = 400) -> None:
    st.dataframe(df, use_container_width=True, hide_index=True, height=height)
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename, mime="text/csv")

def city_filter(df: pd.DataFrame, col: str, key: str) -> pd.DataFrame:
    if df.empty or col not in df.columns:
        return df.copy()
    cities = sorted(df[col].dropna().astype(str).unique().tolist())
    chosen = st.multiselect("Filter City / Feed", cities, default=cities, key=key)
    return df[df[col].astype(str).isin(chosen)].copy()
if "users_db" not in st.session_state:
    st.session_state["users_db"] = {"admin": "admin", "planner": "transit2026"}
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "current_user" not in st.session_state:
    st.session_state["current_user"] = ""
if "package" not in st.session_state:
    st.session_state["package"] = None
if "trained" not in st.session_state:
    st.session_state["trained"] = None
if "inference" not in st.session_state:
    st.session_state["inference"] = None
if "merges" not in st.session_state:
    st.session_state["merges"] = pd.DataFrame()
if "splits" not in st.session_state:
    st.session_state["splits"] = pd.DataFrame()
#for login page 
def render_login_page() -> None:
    _, center, _ = st.columns([1.1, 1.4, 1.1])
    with center:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="rr-card" style="border-top: 4px solid {CRIMSON}; text-align:center;">
                <span class="rr-accent-badge">RouteRanker 
                  AI-Powered Public Transit Route Optimization
</span></div>
            """,
            unsafe_allow_html=True,
        )
        tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])
        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username", value="admin")
                password = st.text_input("Password", type="password", value="admin")
                submitted = st.form_submit_button("Sign In to RouteRanker", use_container_width=True)
                if submitted:
                    users = st.session_state["users_db"]
                    if username in users and users[username] == password:
                        st.session_state["authenticated"] = True
                        st.session_state["current_user"] = username
                        st.rerun()
                    else:
                        st.error("Invalid username or password. Default demo login: `admin` / `admin`.")
            st.caption("credentials: `admin` / `admin`")
        with tab_signup:
            with st.form("signup_form"):
                new_user = st.text_input("Choose Username")
                new_pass = st.text_input("Choose Password", type="password")
                confirm_pass = st.text_input("Confirm Password", type="password")
                reg = st.form_submit_button("Create Account", use_container_width=True)
                if reg:
                    if not new_user.strip() or not new_pass:
                        st.warning("Username and password are required.")
                    elif new_user in st.session_state["users_db"]:
                        st.warning("Username already exists.")
                    elif new_pass != confirm_pass:
                        st.error("Passwords do not match.")
                    else:
                        st.session_state["users_db"][new_user.strip()] = new_pass
                        st.success("Account created! Switch to Sign In.")
if not st.session_state["authenticated"]:
    render_login_page()
    st.stop()
# Upload page 
def _execute_pipeline_from_package(pkg: dict, run_cv: bool, scope: str, threshold_pct: float, cap_pct: float) -> None:
    with st.spinner("Running pipeline."):
        trained = train_milestone3_models(pkg["master"], run_cv=run_cv)
        inf = run_week6_inference(trained, scope=scope, threshold_pct=threshold_pct, max_cap_pct=cap_pct)
        splits = build_split_candidates(inf)
        merges = build_merge_candidates(pkg.get("bridge", pd.DataFrame()), trained["data"])
        st.session_state["package"] = pkg
        st.session_state["trained"] = trained
        st.session_state["inference"] = inf
        st.session_state["splits"] = splits
        st.session_state["merges"] = merges
def render_upload_page() -> None:
    with st.sidebar:
        st.markdown("## RouteRanker\n" \
        " AI Powered Public Transit Route Optimization")
        st.caption(f"Signed in as **{st.session_state['current_user']}**")
        st.divider()
        st.info("Upload Data")
        st.divider()
        if st.button("Logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()
    st.markdown(
        f"""
        <div class="rr-card" style="border-left: 4px solid {CRIMSON};">
            <span class="rr-accent-badge">DATA INGESTION </span>
            <p style="color:{TEXT_MUTED}; margin:0;">
                Upload data in form of ZIP or CSV </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_up, col_cfg = st.columns([1.45, 1.0])
    with col_up:
        uploaded = st.file_uploader(
            "Drop your data here",
            type=["zip", "csv"],
            accept_multiple_files=False,
        )
        local_master = ROOT_DIR / "my data" / "ROUTERANKER_MASTER_DATASET.csv"
        if not local_master.exists():
            local_master = ROOT_DIR / "new datamaster" / "ROUTERANKER_MASTER_DATASET.csv"
        if uploaded is not None:
            try:
                pkg = load_uploaded_package(uploaded.getvalue(), uploaded.name)
                st.success(f"Loaded successfully!")
                inv_df = pd.DataFrame(
                    [{"File / Table": k, "Rows": f"{v:,}"} for k, v in pkg["file_inventory"].items()]
                )
                st.dataframe(inv_df, use_container_width=True, hide_index=True)
                st.session_state["_staged_pkg"] = pkg
            except Exception as exc:
                st.error(f"Could not parse uploaded file: {exc}")
    with col_cfg:
        st.markdown("### Pipeline Settings ")
        run_cv = st.checkbox("Run 5 Fold Cross Validation ", value=True)
        inf_scope = st.selectbox(
            "Inference ",
            ["Unseen Holdout Set (20%)", "Full Dataset"],
            index=0,
        )
        threshold_pct = st.slider("Over/Underutilization Band (±%)", 10, 50, 25, 5) / 100.0
        cap_pct = st.slider("Capped Review Scenario Max Step (±%)", 5, 30, 10, 5) / 100.0
        staged = st.session_state.get("_staged_pkg")
        if st.button(" Train Models & Launch Dashboard", use_container_width=True, disabled=staged is None):
            _execute_pipeline_from_package(staged, run_cv, inf_scope, threshold_pct, cap_pct)
            st.rerun()
        if local_master.exists():
            st.divider()
            if st.button(" Load Local Preprocessed Folder", use_container_width=True):
                folder = local_master.parent
                pkg = {
                    "master": pd.read_csv(folder / "ROUTERANKER_MASTER_DATASET.csv", low_memory=False),
                    "bridge": pd.read_csv(folder / "SUPPORT_route_stop_bridge.csv", low_memory=False)
                    if (folder / "SUPPORT_route_stop_bridge.csv").exists() else pd.DataFrame(),
                    "stops": pd.read_csv(folder / "SUPPORT_stops.csv", low_memory=False)
                    if (folder / "SUPPORT_stops.csv").exists() else pd.DataFrame(),
                    "shapes": pd.read_csv(folder / "SUPPORT_shapes.csv", low_memory=False)
                    if (folder / "SUPPORT_shapes.csv").exists() else pd.DataFrame(),
                    "hourly": pd.read_csv(folder / "SUPPORT_hourly_activity.csv", low_memory=False)
                    if (folder / "SUPPORT_hourly_activity.csv").exists() else pd.DataFrame(),
                    "data_mode": f"Local Folder ({folder.name})",
                    "file_inventory": {"ROUTERANKER_MASTER_DATASET.csv": 0},
                }
                _execute_pipeline_from_package(pkg, run_cv, inf_scope, threshold_pct, cap_pct)
                st.rerun()
if st.session_state["trained"] is None or st.session_state["inference"] is None:
    render_upload_page()
    st.stop()
#side bar menu
MENU_ITEMS = [
    "Dashboard",
    "Route Performance Prediction",
    "Overutilized / Underutilized Routes",
    "Route Clustering",
    "Trip Frequency Optimization",
    "Route Merge & Split",
    "Impact Analysis",
    "Trained Model Explorer",
    "Geographical Map",
    "SHAP Explainability",
]
if "active_page" not in st.session_state or st.session_state["active_page"] not in MENU_ITEMS:
    st.session_state["active_page"] = MENU_ITEMS[0]
pkg = st.session_state["package"]
trained = st.session_state["trained"]
inf = st.session_state["inference"]
merges = st.session_state["merges"]
splits = st.session_state["splits"]
with st.sidebar:
    st.markdown("## RouteRanker")
    st.divider()
    for item in MENU_ITEMS:
        is_active = st.session_state["active_page"] == item
        if st.button(
            item,
            key=f"nav_{item}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state["active_page"] = item
            st.rerun()
    st.divider()
    st.caption(f"Routes in Master: **{len(trained['data']):,}**")
    st.caption(f"Inference Rows: **{len(inf):,}**")
    st.caption(f"Selected Reg: **{trained['selected_reg_name']}**")
    st.caption(f"Selected Cls: **{trained['selected_cls_name']}**")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("New Data", use_container_width=True):
            st.session_state["trained"] = None
            st.session_state["inference"] = None
            st.session_state.pop("_staged_pkg", None)
            st.rerun()
    with c2:
        if st.button("Logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()
page = (
    "Model Explorer"
    if st.session_state["active_page"] == "Trained Model Explorer"
    else st.session_state["active_page"]
)
# dashborad pages
if page == "Dashboard":
    st.markdown("## Dashboard Overview")
    cur_trips = float(inf["Actual_Trips"].sum())
    cap_trips = float(inf["Scenario_Trips_Capped"].sum())
    diff_trips = cap_trips - cur_trips
    pct_change = (diff_trips / cur_trips * 100.0) if cur_trips else 0.0
    flagged_n = int((inf["Route_Status"] != "Balanced").sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Routes Analyzed", f"{len(inf):,}")
    k2.metric("Current Scheduled Trips", f"{cur_trips:,.0f}")
    k3.metric("Capped Scenario Trips", f"{cap_trips:,.0f}", delta=f"{pct_change:+.2f}%")
    k4.metric("Flagged Routes (±25% Band)", f"{flagged_n:,}")
    left, right = st.columns(2)
    with left:
        bar_df = pd.DataFrame({
            "Scenario": ["Current Scheduled", "Capped Review (±10%)", "Model Baseline"],
            "Trips": [cur_trips, cap_trips, float(inf["Baseline_Target_Trips"].sum())],
        })
        fig = px.bar(
            bar_df, x="Scenario", y="Trips", text_auto=".0f",
            color="Scenario", color_discrete_sequence=[CRIMSON, "#38BDF8", "#10B981"],
        )
        st.plotly_chart(style_fig(fig, "Scheduled vs Scenario Trip Volume"), use_container_width=True)
    with right:
        act_counts = inf["Action"].value_counts().rename_axis("Action").reset_index(name="Routes")
        fig2 = px.pie(
            act_counts, names="Action", values="Routes", hole=0.45,
            color_discrete_sequence=[CRIMSON, "#38BDF8", "#10B981", "#F59E0B"],
        )
        st.plotly_chart(style_fig(fig2, "Optimization Review Categories"), use_container_width=True)
    city_summary = inf.groupby("source_dataset", as_index=False).agg(
        Routes=("route_id", "count"),
        Actual_Trips=("Actual_Trips", "sum"),
        Predicted_Trips=("Predicted_Trips", "sum"),
        Capped_Trips=("Scenario_Trips_Capped", "sum"),
    ).sort_values("Actual_Trips", ascending=False)
    fig3 = px.bar(
        city_summary, x="source_dataset", y=["Actual_Trips", "Predicted_Trips"],
        barmode="group", color_discrete_sequence=[CRIMSON, "#38BDF8"],
    )
    st.plotly_chart(style_fig(fig3, "City / Feed Scheduled vs Model Baseline Trips", height=380), use_container_width=True)
elif page == "Route Performance Prediction":
    st.markdown("## Route Performance Prediction")
    st.caption(f"Regression predictions using **{trained['selected_reg_name']}** and activity band via **{trained['selected_cls_name']}**.")
    filtered = city_filter(inf, "source_dataset", "perf_city")
    statuses = sorted(filtered["Route_Status"].unique().tolist())
    chosen_status = st.multiselect("Route Status", statuses, default=statuses, key="perf_status")
    filtered = filtered[filtered["Route_Status"].isin(chosen_status)].copy()
    c1, c2 = st.columns(2)
    with c1:
        fig_sc = px.scatter(
            filtered, x="Actual_Trips", y="Predicted_Trips", color="Route_Status",
            hover_data=[c for c in ["route_id", "source_dataset", "Predicted_Activity_Band"] if c in filtered.columns],
            color_discrete_sequence=[CRIMSON, "#10B981", "#38BDF8"],
        )
        max_v = max(float(filtered["Actual_Trips"].max() or 1), float(filtered["Predicted_Trips"].max() or 1))
        fig_sc.add_trace(go.Scatter(x=[0, max_v], y=[0, max_v], mode="lines", name="Ideal (y=x)", line=dict(dash="dash", color="#94A3B8")))
        st.plotly_chart(style_fig(fig_sc, "Actual vs Predicted Scheduled Trips"), use_container_width=True)
    with c2:
        fig_err = px.histogram(
            filtered, x="Trip_Difference", nbins=40, color_discrete_sequence=[CRIMSON],
        )
        fig_err.add_vline(x=0, line_dash="dash", line_color="#FFFFFF")
        st.plotly_chart(style_fig(fig_err, "Residual Error Distribution (Actual - Predicted)"), use_container_width=True)
    cols = [
        c for c in [
            "route_id", "route_short_name", "source_dataset", "Actual_Trips",
            "Predicted_Trips", "Trip_Difference", "Absolute_Difference",
            "Route_Status", "Predicted_Activity_Band",
        ] if c in filtered.columns
    ]
    show_table_with_download(filtered[cols], "Route_Performance_Predictions.csv")
elif page == "Overutilized / Underutilized Routes":
    st.markdown("## Overutilized / Underutilized Routes")
    st.warning("note: Overutilized = Excess Supply, Underutilized = Service Gap because we didnt have passenger data ")
    filtered = city_filter(inf, "source_dataset", "ou_city")
    over_df = filtered[filtered["Route_Status"].str.startswith("Overutilized")].sort_values("Trip_Difference", ascending=False)
    under_df = filtered[filtered["Route_Status"].str.startswith("Underutilized")].sort_values("Trip_Difference", ascending=True)
    bal_df = filtered[filtered["Route_Status"] == "Balanced"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Overutilized (Excess Supply)", f"{len(over_df):,}")
    m2.metric("Underutilized (Service Gap)", f"{len(under_df):,}")
    m3.metric("Balanced Routes", f"{len(bal_df):,}")
    tab_over, tab_under = st.tabs(["🔺 Overutilized Routes", "🔻 Underutilized Routes"])
    with tab_over:
        if not over_df.empty:
            top_o = over_df.head(15).copy()
            top_o["Label"] = top_o["source_dataset"].astype(str) + " | " + top_o["route_id"].astype(str)
            fig_o = px.bar(top_o, x="Trip_Difference", y="Label", orientation="h", color_discrete_sequence=[CRIMSON])
            st.plotly_chart(style_fig(fig_o, "Top 15 Overutilized Routes (Actual - Predicted)", height=400), use_container_width=True)
            show_table_with_download(over_df, "Overutilized_Routes.csv")
        else:
            st.info("No overutilized routes found under current filters.")
    with tab_under:
        if not under_df.empty:
            top_u = under_df.head(15).copy()
            top_u["Label"] = top_u["source_dataset"].astype(str) + " | " + top_u["route_id"].astype(str)
            top_u["Gap"] = top_u["Predicted_Trips"] - top_u["Actual_Trips"]
            fig_u = px.bar(top_u, x="Gap", y="Label", orientation="h", color_discrete_sequence=["#38BDF8"])
            st.plotly_chart(style_fig(fig_u, "Top 15 Underutilized Routes (Predicted - Actual)", height=400), use_container_width=True)
            show_table_with_download(under_df, "Underutilized_Routes.csv")
        else:
            st.info("No underutilized routes found under current filters.")
elif page == "Route Clustering":
    st.markdown("## Route Clustering")
    tab_km, tab_db = st.tabs(["KMeans Operational Clustering", "DBSCAN Density & Geo Stop Clustering"])
    with tab_km:
        candidates = ["route_length_km", "unique_stops", "avg_stops_per_trip", "service_span_hours", "trip_count"]
        avail = [c for c in candidates if c in trained["data"].columns]
        chosen_feats = st.multiselect("Operational Features", avail, default=avail)
        if len(chosen_feats) < 2:
            st.info("Select at least 2 numeric features.")
        else:
            sweep_df = compute_kmeans_sweep(trained["data"], chosen_feats, k_min=2, k_max=8)
            if not sweep_df.empty:
                sc1, sc2 = st.columns(2)
                with sc1:
                    st.plotly_chart(style_fig(px.line(sweep_df, x="K", y="Inertia", markers=True, color_discrete_sequence=[CRIMSON]), "Elbow Method (Inertia)", height=320), use_container_width=True)
                with sc2:
                    st.plotly_chart(style_fig(px.line(sweep_df, x="K", y="Silhouette_Score", markers=True, color_discrete_sequence=["#38BDF8"]), "Silhouette Score by K", height=320), use_container_width=True)
            max_k = min(10, len(trained["data"]) - 1)
            if max_k < 2:
                st.info("At least 3 routes are required for KMeans clustering.")
                st.stop()
            k_val = st.slider("Number of KMeans Clusters (K)", 2, max_k, min(7, max_k))
            vals = trained["data"][chosen_feats].apply(pd.to_numeric, errors="coerce")
            mat = StandardScaler().fit_transform(SimpleImputer(strategy="median").fit_transform(vals))
            labels = KMeans(n_clusters=k_val, random_state=42, n_init=10).fit_predict(mat)
            cl_df = trained["data"].copy()
            cl_df["Cluster"] = labels.astype(str)
            fig_km = px.scatter(
                cl_df, x="unique_stops" if "unique_stops" in chosen_feats else chosen_feats[0],
                y="trip_count" if "trip_count" in chosen_feats else chosen_feats[1],
                color="Cluster", hover_data=["route_id", "source_dataset"],
                color_discrete_sequence=CHART_COLORS,
            )
            st.plotly_chart(style_fig(fig_km, f"KMeans Route Clusters (K={k_val})"), use_container_width=True)
            prof = cl_df.groupby("Cluster", as_index=False)[chosen_feats].mean(numeric_only=True).round(2)
            prof["Route_Count"] = cl_df.groupby("Cluster")["route_id"].count().values
            show_table_with_download(prof, "KMeans_Cluster_Profiles.csv", label="Download Cluster Profiles", height=300)
    with tab_db:
        stops_df = pkg.get("stops", pd.DataFrame())
        if not stops_df.empty and {"stop_lat", "stop_lon"}.issubset(stops_df.columns):
            st.markdown("### Geographical Stop DBSCAN Clustering") 
            dc1, dc2 = st.columns(2)
            eps_km = dc1.slider("DBSCAN Radius (km)", 0.1, 3.0, 0.5, 0.1)
            min_samp = dc2.slider("Min Stops per Cluster", 3, 20, 5)
            geo_res = run_dbscan_geo_stops(stops_df, eps_km=eps_km, min_samples=min_samp)
            if not geo_res.empty:
                n_clusters = int(geo_res.loc[geo_res["DBSCAN_Cluster"] != -1, "DBSCAN_Cluster"].nunique())
                n_noise = int((geo_res["DBSCAN_Cluster"] == -1).sum())
                g1, g2, g3 = st.columns(3)
                g1.metric("Stops Clustered", f"{len(geo_res):,}")
                g2.metric("Geo Clusters Found", f"{n_clusters:,}")
                g3.metric("Noise / Outlier Stops (-1)", f"{n_noise:,}")
                fig_geo_db = px.scatter(
                    geo_res, x="stop_lon", y="stop_lat", color=geo_res["DBSCAN_Cluster"].astype(str),
                    hover_data=[c for c in ["stop_id", "stop_name", "source_dataset"] if c in geo_res.columns],
                    color_discrete_sequence=CHART_COLORS,
                )
                fig_geo_db.update_layout(showlegend=False)
                st.plotly_chart(style_fig(fig_geo_db, "Geographical Stop Clusters (DBSCAN)"), use_container_width=True)
        else:
            st.info("No `SUPPORT_stops.csv` coordinates found — running Feature-Space DBSCAN on routes instead.")
            eps_f = st.slider("Feature DBSCAN eps", 0.2, 4.0, 0.8, 0.1)
            min_f = st.slider("Min Samples", 2, 20, 5)
            feats = [c for c in ["route_length_km", "unique_stops", "avg_stops_per_trip", "service_span_hours", "trip_count"] if c in trained["data"].columns]
            mat = StandardScaler().fit_transform(SimpleImputer(strategy="median").fit_transform(trained["data"][feats]))
            db_labels = DBSCAN(eps=eps_f, min_samples=min_f).fit_predict(mat)
            db_df = trained["data"].copy()
            db_df["DBSCAN_Cluster"] = db_labels.astype(str)
            st.plotly_chart(style_fig(px.scatter(db_df, x=feats[1], y=feats[-1], color="DBSCAN_Cluster", color_discrete_sequence=CHART_COLORS), "Feature-Space DBSCAN"), use_container_width=True)
elif page == "Trip Frequency Optimization":
    st.markdown("## Trip Frequency Optimization")
    st.caption("Compares actual scheduled trips against model predicted baseline with priority ranking.")
    filtered = city_filter(inf, "source_dataset", "freq_city")
    priorities = ["High", "Medium", "Low"]
    chosen_pri = st.multiselect("Review Priority", priorities, default=priorities)
    filtered = filtered[filtered["Review_Priority"].isin(chosen_pri)]
    actions = sorted(filtered["Action"].unique().tolist())
    chosen_act = st.multiselect("Recommendation Action", actions, default=actions)
    filtered = filtered[filtered["Action"].isin(chosen_act)]
    f1, f2, f3 = st.columns(3)
    f1.metric("Filtered Routes", f"{len(filtered):,}")
    f2.metric("High Priority Reviews", f"{int((filtered['Review_Priority'] == 'High').sum()):,}")
    f3.metric("Net Capped Trip Change", f"{filtered['Scenario_Trip_Change'].sum():+,.0f}")
    cols = [
        c for c in [
            "source_dataset", "route_id", "route_short_name", "Action", "Review_Priority",
            "Actual_Trips", "Predicted_Trips", "Scenario_Trips_Capped", "Scenario_Trip_Change",
            "Relative_Baseline_Gap", "route_length_km", "unique_stops",
        ] if c in filtered.columns
    ]
    show_table_with_download(filtered[cols], "Trip_Frequency_Optimization.csv")
elif page == "Route Merge & Split":
    st.markdown("## Route Merge & Split Candidates")
    tab_m, tab_s = st.tabs(["Shared Stop Merge Candidates", "Long Route Split Candidates"])
    with tab_m:
        if merges.empty:
            st.info("No merge candidates met the similarity thresholds.")
        else:
            m_data = city_filter(merges, "City", "merge_city")
            if "Jaccard_Similarity" in m_data.columns:
                min_j = st.slider("Minimum Jaccard Stop Similarity", 0.50, 1.00, 0.50, 0.05)
                m_data = m_data[pd.to_numeric(m_data["Jaccard_Similarity"], errors="coerce") >= min_j]
                st.metric("Matching Route Pairs", f"{len(m_data):,}")
                if not m_data.empty:
                    st.plotly_chart(style_fig(px.histogram(m_data, x="Jaccard_Similarity", nbins=20, color_discrete_sequence=[CRIMSON]), "Jaccard Similarity Distribution", height=340), use_container_width=True)
            show_table_with_download(m_data, "Route_Merge_Candidates.csv")
    with tab_s:
        if splits.empty:
            st.info("No routes met the top-decile (90th percentile) length & stop split criteria.")
        else:
            s_data = city_filter(splits, "source_dataset", "split_city")
            st.metric("Split Review Candidates (Top Decile Length & Stops)", f"{len(s_data):,}")
            fig_sp = px.scatter(
                s_data, x="route_length_km", y="unique_stops", color="source_dataset",
                hover_data=["route_id", "Actual_Trips"], color_discrete_sequence=CHART_COLORS,
            )
            st.plotly_chart(style_fig(fig_sp, "Long-Route Split Candidates", height=380), use_container_width=True)
            show_table_with_download(s_data, "Route_Split_Candidates.csv")
elif page == "Impact Analysis":
    st.markdown("## Impact Analysis (Current vs Optimized Scenarios)")
    data = city_filter(inf, "source_dataset", "impact_city")
    cur = float(data["Actual_Trips"].sum())
    cap = float(data["Scenario_Trips_Capped"].sum())
    base = float(data["Baseline_Target_Trips"].sum())
    cap_diff = cap - cur
    cap_pct = (cap_diff / cur * 100.0) if cur else 0.0
    i1, i2, i3, i4 = st.columns(4)
    i1.metric("Current Total Trips", f"{cur:,.0f}")
    i2.metric("Capped Scenario (±10%)", f"{cap:,.0f}", delta=f"{cap_pct:+.2f}%")
    i3.metric("Uncapped Model Baseline", f"{base:,.0f}", delta=f"{((base - cur) / cur * 100 if cur else 0):+.2f}%")
    i4.metric("Routes Adjusted", f"{int((data['Scenario_Trip_Change'] != 0).sum()):,}")
    city_imp = data.groupby("source_dataset", as_index=False).agg(
        Current_Trips=("Actual_Trips", "sum"),
        Capped_Scenario=("Scenario_Trips_Capped", "sum"),
        Baseline_Target=("Baseline_Target_Trips", "sum"),
    )
    fig_imp = px.bar(
        city_imp, x="source_dataset", y=["Current_Trips", "Capped_Scenario", "Baseline_Target"],
        barmode="group", color_discrete_sequence=[CRIMSON, "#38BDF8", "#10B981"],
    )
    st.plotly_chart(style_fig(fig_imp, "City-Wise Optimization Impact Comparison"), use_container_width=True)
    show_table_with_download(
        data[["source_dataset", "route_id", "Actual_Trips", "Predicted_Trips", "Scenario_Trips_Capped", "Scenario_Trip_Change", "Action"]],
        "Week6_Impact_Analysis.csv",
    )
elif page == "Model Explorer":
    st.markdown("## Trained Model Explorer")
    tab_reg, tab_cls, tab_workflow = st.tabs(["Regression Models", "Classification Models", "Workflow"])
    with tab_reg:
        selection_basis = "Lowest CV RMSE" if trained["reg_metrics"]["CV_RMSE_Mean"].notna().any() else "Lowest holdout RMSE"
        st.success(f"Auto-selected Regression Model ({selection_basis}): **{trained['selected_reg_name']}**")
        st.dataframe(trained["reg_metrics"], use_container_width=True, hide_index=True)
        fig_rm = px.bar(
            trained["reg_metrics"], x="Model", y=["Holdout_RMSE", "CV_RMSE_Mean"],
            barmode="group", color_discrete_sequence=[CRIMSON, "#38BDF8"],
        )
        st.plotly_chart(style_fig(fig_rm, "Regression RMSE Comparison (Lower is Better)", height=360), use_container_width=True)
    with tab_cls:
        st.success(f"Auto-selected Classification Model (Highest Holdout F1): **{trained['selected_cls_name']}**")
        st.dataframe(trained["cls_metrics"], use_container_width=True, hide_index=True)
        cms = trained["confusion_matrices"]
        cols_cm = st.columns(len(cms))
        labels = trained["label_encoder"].classes_.tolist()
        for col_ui, (mname, cm) in zip(cols_cm, cms.items()):
            with col_ui:
                fig_cm = px.imshow(
                    cm, x=labels, y=labels, text_auto=True,
                    color_continuous_scale=[[0, CHARCOAL], [1, CRIMSON]],
                )
                st.plotly_chart(style_fig(fig_cm, f"Confusion Matrix: {mname}", height=340), use_container_width=True)
    with tab_workflow:
        st.markdown("### RouteRanker System Architecture & Workflow")
        wf_path = ROOT_DIR / "backend" / "architect.png"
        if not wf_path.exists():
            wf_path = ROOT_DIR / "backend" / "architect.png"
        if wf_path.exists():
            st.image(str(wf_path), caption="RouteRanker End-to-End Architecture & Workflow", use_container_width=True)
        else:
            st.warning("`architect.png` not found in `backend/`.")
elif page == "Geographical Map":
    st.markdown("## Geographical Route Map")
    bridge = pkg.get("bridge", pd.DataFrame())
    stops = pkg.get("stops", pd.DataFrame())
    if bridge.empty or stops.empty:
        st.warning("`SUPPORT_route_stop_bridge.csv` or `SUPPORT_stops.csv` was not included in the uploaded package.")
    else:
        mc1, mc2, mc3 = st.columns([1, 1, 1])
        cities = sorted(bridge["source_dataset"].dropna().astype(str).unique().tolist())
        sel_city = mc1.selectbox("City / Transit Feed", cities)
        c_bridge = bridge[bridge["source_dataset"].astype(str) == sel_city]
        r_ids = sorted(c_bridge["route_id"].dropna().astype(str).unique().tolist())
        sel_route = mc2.selectbox("Route ID", r_ids)
        map_style_choice = mc3.selectbox(
            "Map View",
            [
                "Google Hybrid",
                "Google Satellite",
                "Google Street Map",
                "Satellite",
                "OpenStreetMap",
            ],
            index=0,
        )
        r_stops = c_bridge[c_bridge["route_id"].astype(str) == sel_route].copy()
        if "min_stop_sequence" in r_stops.columns:
            r_stops["min_stop_sequence"] = pd.to_numeric(r_stops["min_stop_sequence"], errors="coerce")
            r_stops = r_stops.sort_values("min_stop_sequence")
        s_sub = stops[stops["source_dataset"].astype(str) == sel_city].copy()
        r_stops["stop_id"] = r_stops["stop_id"].astype(str)
        s_sub["stop_id"] = s_sub["stop_id"].astype(str)
        pts = r_stops.merge(s_sub, on=["source_dataset", "stop_id"], how="left")
        pts["stop_lat"] = pd.to_numeric(pts["stop_lat"], errors="coerce")
        pts["stop_lon"] = pd.to_numeric(pts["stop_lon"], errors="coerce")
        pts = pts.dropna(subset=["stop_lat", "stop_lon"])
        if pts.empty:
            st.info("No valid stop coordinates for this route.")
        else:
            center_lat = float(pts["stop_lat"].mean())
            center_lon = float(pts["stop_lon"].mean())
            coords = list(zip(pts["stop_lat"].tolist(), pts["stop_lon"].tolist()))
            try:
                import folium

                tile_configs = {
                    "Google Hybrid": (
                        "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
                        "Google Hybrid",
                    ),
                    "Google Satellite": (
                        "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
                        "Google Satellite",
                    ),
                    "Google Street Map": (
                        "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}",
                        "Google Streets",
                    ),
                    "Satellite": (
                        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                        "Esri World Imagery",
                    ),
                    "OpenStreetMap": ("OpenStreetMap", "OpenStreetMap"),
                }
                m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles=None)
                for lname, (ltiles, lattr) in tile_configs.items():
                    folium.TileLayer(
                        tiles=ltiles,
                        attr=lattr,
                        name=lname,
                        show=(lname == map_style_choice),
                    ).add_to(m)
                if len(coords) >= 2:
                    folium.PolyLine(
                        coords,
                        color=CRIMSON,
                        weight=4.5,
                        opacity=0.92,
                        tooltip=f"{sel_city} · Route {sel_route}",
                    ).add_to(m)
                for idx_row, row_pt in pts.iterrows():
                    sname = str(row_pt.get("stop_name", row_pt["stop_id"]))
                    seq = row_pt.get("min_stop_sequence", "")
                    folium.CircleMarker(
                        location=[float(row_pt["stop_lat"]), float(row_pt["stop_lon"])],
                        radius=5,
                        color=CRIMSON,
                        fill=True,
                        fill_color="#FFFFFF",
                        fill_opacity=1.0,
                        popup=f"Stop: {sname} (Seq: {seq})",
                        tooltip=f"{sname}",
                    ).add_to(m)

                if len(coords) >= 2:
                    m.fit_bounds([
                        [float(pts["stop_lat"].min()), float(pts["stop_lon"].min())],
                        [float(pts["stop_lat"].max()), float(pts["stop_lon"].max())],
                    ])
                folium.LayerControl().add_to(m)
                components.html(m._repr_html_(), height=580, scrolling=False)
            except ImportError:
                st.warning("`folium` not installed — run `pip install folium` for interactive Satellite/Street tile maps. Showing fallback geo plot.")
                hover_txt = pts["stop_name"].astype(str) if "stop_name" in pts.columns else pts["stop_id"].astype(str)
                fig_map = go.Figure(go.Scattergeo(
                    lat=pts["stop_lat"],
                    lon=pts["stop_lon"],
                    mode="lines+markers",
                    line=dict(color=CRIMSON, width=3),
                    marker=dict(size=7, color="#FFFFFF"),
                    text=hover_txt,
                    name="Route Stops",
                ))
                fig_map.update_geos(fitbounds="locations", visible=True, bgcolor=MATTE_BLACK)
                fig_map.update_layout(
                    height=560,
                    paper_bgcolor=MATTE_BLACK,
                    font=dict(color=TEXT_WHITE),
                    margin=dict(l=0, r=0, t=40, b=0),
                    title=f"Ordered Stops: {sel_city} · Route {sel_route}",
                )
                st.plotly_chart(fig_map, use_container_width=True)
            st.metric("Mapped Stops", f"{len(pts):,}")
            show_table_with_download(
                pts[[c for c in ["min_stop_sequence", "stop_id", "stop_name", "stop_lat", "stop_lon"] if c in pts.columns]],
                f"Route_{sel_city}_{sel_route}_Stops.csv",
            )
elif page == "SHAP Explainability":
    st.markdown("## SHAP Explainability")
    st.caption("Global feature contributions explaining how the selected regression model predicts scheduled trip counts.")
    sample_n = st.slider("SHAP Sample Size (routes)", 40, 250, 100, 20)
    imp_df, shap_vals, sample_df = compute_shap_importance(trained, sample_n=sample_n)
    top_imp = imp_df.head(15).sort_values("Mean_Absolute_SHAP", ascending=True)
    fig_shap = px.bar(
        top_imp, x="Mean_Absolute_SHAP", y="Feature", orientation="h",
        color_discrete_sequence=[CRIMSON],
    )
    st.plotly_chart(style_fig(fig_shap, "Global Mean |SHAP| Feature Importance (Top 15)", height=500), use_container_width=True)
    show_table_with_download(imp_df, "SHAP_Global_Importance.csv", height=320)
st.divider()
st.caption("RouteRanker · ©  developed by Amit Singh 2026 ")
#infosys internship program
