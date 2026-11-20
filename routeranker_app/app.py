"""RouteRanker dashboard (Streamlit).  Run with:  streamlit run app.py"""
import html as html_lib
import tempfile
from pathlib import Path

import folium
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from folium.plugins import HeatMap

import auth
import core

st.set_page_config(page_title="RouteRanker", page_icon="🚌", layout="wide")

ACTION_COLORS = {"Increase frequency": "#d62728", "Reduce frequency": "#1f77b4", "Split": "#9467bd",
                 "Merge": "#ff7f0e", "Absorb merged route": "#2ca02c", "Keep as is": "#7f7f7f"}
CLASS_COLORS = {"overcrowded": "#d62728", "underutilized": "#1f77b4", "balanced / uncertain": "#bdbdbd"}
PRESETS = {"Balanced": dict(conf=0.5, up=2.0, down=0.5, merge=0.8, long=25),
           "Reduce overcrowding": dict(conf=0.45, up=3.0, down=0.7, merge=0.8, long=25),
           "Save buses": dict(conf=0.5, up=1.3, down=0.3, merge=0.7, long=40),
           "Custom": None}
SHOW_COLS = ["route_uid", "route_long_name", "agency_id", "cluster_name", "problem_type", "inefficiency_score",
             "trips_per_hr", "route_km", "n_unique_stops", "max_overlap"]

st.markdown("""<style>
.card-title{font-size:0.78rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:#31333f;margin:0 0 .3rem 0}
div[data-testid="stMetricValue"]{font-size:2rem}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- helpers
@st.cache_data(show_spinner="Running the full analysis (features, clustering, models). This takes about a minute...")
def analyse(folder: str, city: str):
    return core.run_analysis(folder, city)


def save_uploads(files) -> str:
    folder = Path(tempfile.mkdtemp(prefix="routeranker_"))
    for f in files:
        (folder / f.name).write_bytes(f.getvalue())
    return str(folder)


def show_map(m, height=480):
    components.html(m.get_root().render(), height=height)


ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services"      # public tiles, no API key needed
MAP_STYLES = {
    "Satellite": [(f"{ESRI}/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}", "Imagery © Esri, Maxar, Earthstar Geographics"),
                  (f"{ESRI}/Reference/World_Boundaries_and_Places/MapServer/tile/{{z}}/{{y}}/{{x}}", "Labels © Esri")],
    "Street": [(f"{ESRI}/World_Street_Map/MapServer/tile/{{z}}/{{y}}/{{x}}", "Map © Esri, HERE, Garmin, OpenStreetMap contributors")],
}
MAP_CSS = """<style>
.stop-label,.route-label{white-space:nowrap;font-family:Arial,sans-serif;pointer-events:none}
.stop-label{font-size:11px;font-weight:700;color:#fff;transform:translate(8px,-7px);
  text-shadow:-1px -1px 0 #000,1px -1px 0 #000,-1px 1px 0 #000,1px 1px 0 #000}
.stop-key{font-size:12px;color:#ffe066}
.route-label{font-size:11px;font-weight:700;color:#111;background:rgba(255,255,255,.92);border:1px solid #333;
  border-radius:4px;padding:0 4px;transform:translate(-50%,-50%)}
.hide-stops .stop-label:not(.stop-key){display:none}
.hide-routes .route-label{display:none}
</style>"""


def base_map(lat, lon, zoom=10, stop_zoom=14):
    """Base map in the style chosen by the user. Stop names appear from zoom level `stop_zoom`."""
    style = st.session_state.get("map_style", "Satellite")
    m = folium.Map(location=[float(lat), float(lon)], zoom_start=zoom, tiles=None, control_scale=True)
    if style == "Light":
        folium.TileLayer("cartodbpositron", name="Light").add_to(m)
    else:
        for i, (url, attr) in enumerate(MAP_STYLES[style]):
            folium.TileLayer(tiles=url, attr=attr, name=style if i == 0 else "Place names", max_zoom=19,
                             overlay=i > 0).add_to(m)
    m.get_root().header.add_child(folium.Element(MAP_CSS))
    js = ("window.addEventListener('load',function(){var map=window['%s'];if(!map){return;}"
          "function upd(){var z=map.getZoom(),c=map.getContainer();"
          "c.classList.toggle('hide-stops',z<%d);c.classList.toggle('hide-routes',z<10);}"
          "map.on('zoomend',upd);upd();if(map.attributionControl){map.attributionControl.setPrefix(false);}});"
          % (m.get_name(), stop_zoom))
    m.get_root().script.add_child(folium.Element(js))
    return m


def card_title(text):
    st.markdown(f"<p class='card-title'>{text}</p>", unsafe_allow_html=True)


def to_windows(hours):
    hours, out, start, prev = sorted(hours), [], None, None
    for i, h in enumerate(hours):
        if start is None:
            start = prev = h
        elif h == prev + 1:
            prev = h
        else:
            out.append((start, prev)); start = prev = h
        if i == len(hours) - 1:
            out.append((start, prev))
    return ", ".join(f"{a:02d}:00-{b + 1:02d}:00" for a, b in out)


def network_map(opt, res, selected=None, top_n=40, labels=True):
    """Density heatmap of stops plus route lines coloured by the suggested action, with readable names."""
    sp, rep = res["stops"], res["rep_stops"]
    routes = (opt[opt["route_id"] == selected["route_id"]] if selected is not None
              else opt[opt["action"] != "Keep as is"].nlargest(top_n, "inefficiency_score"))
    m = base_map(sp["stop_lat"].median(), sp["stop_lon"].median(), 11, stop_zoom=12 if selected is not None else 14)
    HeatMap(sp[["stop_lat", "stop_lon", "n_events"]].values.tolist(), radius=9, blur=14, min_opacity=0.25).add_to(m)
    lines = dict(tuple(rep[rep["route_id"].isin(routes["route_id"])].groupby("route_id")))
    all_pts = []
    for n, (_, r) in enumerate(routes.iterrows()):
        pts = lines.get(r["route_id"])
        if pts is None:
            continue
        pts = pts.sort_values("stop_sequence")
        coords = pts[["stop_lat", "stop_lon"]].values.tolist()
        width = 6 if selected is not None else 3
        folium.PolyLine(coords, color="white", weight=width + 3, opacity=0.85).add_to(m)      # white edge: visible on satellite
        folium.PolyLine(coords, color=ACTION_COLORS.get(r["action"], "#888"), weight=width, opacity=0.95,
                        tooltip=f"{r['route_long_name']}: {r['action']}").add_to(m)
        all_pts += coords
        if selected is not None:
            last = len(pts) - 1
            for i, s in enumerate(pts.itertuples()):
                name = html_lib.escape(str(s.stop_name))
                folium.CircleMarker([s.stop_lat, s.stop_lon], radius=4, color="#222", weight=1, fill=True,
                                    fill_color="#ffffff", fill_opacity=1, tooltip=f"{i + 1}. {s.stop_name}").add_to(m)
                if labels:
                    key = i in (0, last) or s.stop_name == r.get("mid_stop")     # ends and split point are always named
                    folium.Marker([s.stop_lat, s.stop_lon], icon=folium.DivIcon(
                        html=f"<div class='stop-label{' stop-key' if key else ''}'>{i + 1}. {name}</div>",
                        icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)
            if r["action"] == "Split" and isinstance(r.get("mid_stop"), str):
                mid = pts[pts["stop_name"] == r["mid_stop"]]
                if len(mid):
                    folium.Marker([mid.iloc[0]["stop_lat"], mid.iloc[0]["stop_lon"]], tooltip="Split here",
                                  icon=folium.Icon(color="red")).add_to(m)
        elif labels and n < 20:
            folium.Marker(coords[len(coords) // 2], icon=folium.DivIcon(
                html=f"<div class='route-label'>{html_lib.escape(str(r['route_long_name']))}</div>",
                icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)
    if selected is not None and all_pts:
        lats, lons = [p[0] for p in all_pts], [p[1] for p in all_pts]
        m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
    rows = "".join(f"<div><span style='display:inline-block;width:12px;height:12px;background:{c};margin-right:6px'></span>{a}</div>"
                   for a, c in ACTION_COLORS.items() if a != "Keep as is")
    m.get_root().html.add_child(folium.Element(
        "<div style='position:fixed;top:12px;right:12px;z-index:9999;background:white;padding:8px 12px;"
        f"border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font-size:12px'>{rows}</div>"))
    return m


# ----------------------------------------------------------------------------- sign-in
def login_screen():
    """Show the sign-in form (or first-time setup) and stop the script until someone is signed in."""
    st.title("🚌 RouteRanker")
    if not auth.has_users():
        st.subheader("First-time setup: create the Planner account")
        st.caption("The planner loads data, changes settings, downloads results and manages other users.")
        with st.form("setup"):
            u = st.text_input("Username")
            p1 = st.text_input("Password", type="password")
            p2 = st.text_input("Confirm password", type="password")
            created = st.form_submit_button("Create planner account")
        if created:
            err = "Passwords do not match." if p1 != p2 else auth.add_user(u, p1, "planner")
            if err:
                st.error(err)
            else:
                st.success("Account created. Please sign in.")
                st.rerun()
        st.stop()
    st.subheader("Sign in")
    with st.form("login"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")
    if submitted:
        found, err = auth.authenticate(u, p)
        if found:
            st.session_state["user"] = found
            st.rerun()
        else:
            st.error(err)
    st.stop()


user = st.session_state.get("user")
if not user:
    login_screen()
role = user["role"]
is_planner = role == "planner"

# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("🚌 RouteRanker")
st.sidebar.caption(f"Signed in as **{user['username']}** ({role})")
if st.sidebar.button("Log out"):
    st.session_state.pop("user", None)
    st.rerun()

if is_planner:
    with st.sidebar.expander("Data", expanded="folder" not in st.session_state):
        source = st.radio("Data source", ["Upload GTFS files", "Local folder"])
        city = st.text_input("City name", value="Delhi")
        files, folder_text = None, ""
        if source == "Upload GTFS files":
            files = st.file_uploader("routes, trips, stop_times, stops, calendar (.txt)", type=["txt"],
                                     accept_multiple_files=True)
        else:
            folder_text = st.text_input("Folder with GTFS .txt files", value="data/delhi")
        run = st.button("Run analysis", type="primary")

    if run:
        chosen = None
        if source == "Upload GTFS files":
            names = {Path(f.name).stem for f in (files or [])}
            missing = [n for n in core.REQUIRED if n not in names]
            if missing:
                st.sidebar.error("Missing files: " + ", ".join(m + ".txt" for m in missing))
            else:
                chosen = save_uploads(files)
        else:
            chosen = folder_text
        if chosen:
            st.session_state["folder"], st.session_state["city"] = chosen, city
            auth.save_active_dataset(chosen, city)            # viewers see this dataset

    with st.sidebar.expander("Manage users"):
        st.write(", ".join(f"{n} ({r})" for n, r in auth.list_users().items()))
        with st.form("add_user"):
            new_name = st.text_input("New username")
            new_pw = st.text_input("New password", type="password")
            new_role = st.selectbox("Role", ["viewer", "planner"])
            add = st.form_submit_button("Add user")
        if add:
            err = auth.add_user(new_name, new_pw, new_role)
            if err:
                st.error(err)
            else:
                st.success("User added.")
                st.rerun()
        others = [n for n in auth.list_users() if n != user["username"]]
        if others:
            victim = st.selectbox("Remove user", others)
            if st.button("Remove user"):
                err = auth.delete_user(victim, user["username"])
                if err:
                    st.error(err)
                else:
                    st.rerun()

folder, city_name = st.session_state.get("folder"), st.session_state.get("city")
if not folder:
    shared = auth.load_active_dataset()                       # dataset a planner loaded earlier
    if shared:
        folder, city_name = shared["folder"], shared["city"]

if not folder:
    st.title("🚌 RouteRanker")
    if is_planner:
        st.subheader("Find inefficient bus routes and test improvements before changing a single timetable.")
        st.markdown("""
**How to use**
1. Open **Data** in the sidebar, then upload the GTFS files of a city (or point to a local folder).
2. Click **Run analysis**. The app builds route features, groups routes with KMeans and DBSCAN,
   and predicts which routes are overcrowded or underutilized.
3. Pick a route, choose an optimisation objective and see how merging, splitting and frequency changes affect the network.
""")
    else:
        st.info("No data has been loaded yet. Ask a planner to load a dataset, then refresh this page.")
    st.stop()

try:
    res = analyse(folder, city_name)
except Exception as exc:                        # bad or incomplete GTFS data
    st.error(f"Could not analyse this data: {exc}")
    st.stop()

route_box = st.sidebar.container()                       # filled once the optimisation result exists
st.sidebar.subheader("Time frame")
h0, h1 = st.sidebar.select_slider("Time of day", options=list(range(24)), value=(6, 22),
                                  format_func=lambda h: f"{h:02d}:00")
st.sidebar.subheader("Parameters")
objective = st.sidebar.selectbox("Optimisation objective", [k for k in PRESETS if is_planner or k != "Custom"], index=0)
if PRESETS[objective] is None:
    conf = st.sidebar.slider("Minimum model confidence to flag a route", min_value=0.34, max_value=0.9, value=0.5, step=0.05)
    max_up = st.sidebar.slider("Largest frequency increase (x)", min_value=1.1, max_value=3.0, value=2.0, step=0.1)
    max_down = st.sidebar.slider("Largest frequency reduction (x)", min_value=0.2, max_value=0.9, value=0.5, step=0.05)
    merge_ov = st.sidebar.slider("Shared stops needed to merge", min_value=0.5, max_value=1.0, value=0.8, step=0.05)
    long_pct = st.sidebar.slider("Split overcrowded routes longer than the top (%)", min_value=5, max_value=50, value=25, step=5)
else:
    p = PRESETS[objective]
    conf, max_up, max_down, merge_ov, long_pct = p["conf"], p["up"], p["down"], p["merge"], p["long"]
    st.sidebar.caption(f"Flag routes at {conf:.0%}+ confidence | frequency up to {max_up}x, down to {max_down}x | "
                       f"merge at {merge_ov:.0%} shared stops | split the longest {long_pct}%")

df = res["route_df"].copy()
df["problem_type"] = np.select([df["p_overcrowded"] >= conf, df["p_underutilized"] >= conf],
                               ["overcrowded", "underutilized"], default="balanced / uncertain")
df["inefficiency_score"] = df[["p_overcrowded", "p_underutilized"]].max(axis=1)
opt, impact, summary = core.optimize(df, res["overlap_pairs"], max_up=max_up, max_down=max_down,
                                     merge_overlap=merge_ov, long_quantile=1 - long_pct / 100)
mt = res["metrics"]

with route_box:
    st.subheader("Route selection")
    labels = {"All flagged routes": None}
    for _, r in opt.sort_values("inefficiency_score", ascending=False).iterrows():
        labels[f"{r['route_long_name']} | {r['route_uid']}"] = r["route_uid"]
    choice = st.selectbox("Route", list(labels))
selected = None if labels[choice] is None else opt[opt["route_uid"] == labels[choice]].iloc[0]

# ----------------------------------------------------------------------------- header and KPI cards
st.title("🚌 RouteRanker")
rh = res["route_hour"].assign(headway=lambda d: 60 / d["n_buses"])
net_headway = rh.groupby("hour")["headway"].mean().reset_index()
window_headway = net_headway[net_headway["hour"].between(h0, h1)]["headway"].mean()
act_n = int((~opt["action"].isin(["Keep as is"])).sum())
row = impact.set_index("metric")

k = st.columns(4)
with k[0]:
    with st.container(border=True):
        st.metric("Total routes", f"{len(opt):,}")
with k[1]:
    with st.container(border=True):
        st.metric(f"Avg headway ({h0:02d}:00-{h1:02d}:00)", f"{window_headway:.0f} min")
with k[2]:
    with st.container(border=True):
        st.metric("Routes with a suggestion", f"{act_n:,}")
with k[3]:
    with st.container(border=True):
        st.metric("Bus trips per day (optimised)", f"{row.iloc[5]['after']:,.0f}", f"{row.iloc[5]['change_%']:.1f}%",
                  delta_color="off")

# ----------------------------------------------------------------------------- map and side charts
left, right = st.columns([2, 1])
with left:
    with st.container(border=True):
        card_title("Optimised network map")
        mc1, mc2 = st.columns([2, 1])
        mc1.radio("Map style", ["Satellite", "Street", "Light"], horizontal=True, key="map_style")
        mc2.checkbox("Show names", value=True, key="map_labels")
        show_map(network_map(opt, res, selected, labels=st.session_state.get("map_labels", True)), height=560)
        if selected is not None:
            st.caption(f"{selected['route_long_name']}: {selected['suggestion']}. Zoom in to read every stop name.")
            with st.expander("Stops on this route, in order"):
                stops_in_order = res["rep_stops"][res["rep_stops"]["route_id"] == selected["route_id"]].sort_values("stop_sequence")
                st.dataframe(stops_in_order[["stop_sequence", "stop_name"]].rename(
                    columns={"stop_sequence": "No.", "stop_name": "Stop name"}), use_container_width=True, hide_index=True)
        else:
            st.caption("Heat = how busy each area is. Lines = the 40 routes with the strongest suggestions, coloured by action. "
                       "Pick a route in the sidebar to see all its stop names.")
with right:
    with st.container(border=True):
        card_title("Passenger demand by hour (estimated)")
        hourly = res["hourly"].assign(window=lambda d: np.where(d["hour"].between(h0, h1), "Selected hours", "Other hours"))
        st.plotly_chart(px.bar(hourly, x="hour", y="passenger_index", color="window",
                               color_discrete_map={"Selected hours": "#1f77b4", "Other hours": "#c9d6e8"}),
                        use_container_width=True)
    with st.container(border=True):
        card_title("Highest load per bus (estimated)")
        top = opt.nlargest(8, "load_ratio")
        st.plotly_chart(px.bar(top, x="load_ratio", y="route_long_name", orientation="h", color="problem_type",
                               color_discrete_map=CLASS_COLORS), use_container_width=True)

# ----------------------------------------------------------------------------- bottom row
b1, b2, b3 = st.columns([1.3, 1, 1])
with b1:
    with st.container(border=True):
        card_title("Route efficiency details")
        det = opt[opt["route_uid"] == selected["route_uid"]] if selected is not None else \
            opt[opt["action"] != "Keep as is"].nlargest(12, "inefficiency_score")
        view = det[["route_long_name", "route_km", "trips_per_hr", "headway_min", "action"]].rename(columns={
            "route_long_name": "Route", "route_km": "Length (km)", "trips_per_hr": "Trips/hr",
            "headway_min": "Headway (min)", "action": "Action"})
        st.dataframe(view.round(1), use_container_width=True, hide_index=True)
with b2:
    with st.container(border=True):
        card_title("Average headway by hour")
        lines = net_headway.assign(series="Whole network")
        if selected is not None:
            mine = rh[rh["route_id"] == selected["route_id"]].groupby("hour")["headway"].mean().reset_index()
            lines = pd.concat([lines, mine.assign(series=selected["route_long_name"])])
        st.plotly_chart(px.line(lines, x="hour", y="headway", color="series"), use_container_width=True)
with b3:
    with st.container(border=True):
        card_title("Suggested actions")
        acts = opt["action"].value_counts().reset_index()
        st.plotly_chart(px.pie(acts, names="action", values="count", hole=0.5, color="action",
                               color_discrete_map=ACTION_COLORS), use_container_width=True)

# ----------------------------------------------------------------------------- deep dive
st.divider()
tab_traffic, tab_clusters, tab_pred, tab_scen, tab_about = st.tabs(
    ["Traffic details", "Route clusters", "Model predictions", "Scenario comparison", "About"])

with tab_traffic:
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.line(res["hourly_by_agency"], x="hour", y="stop_events", color="agency_id", markers=True,
                            title="Service volume by agency"), use_container_width=True)
    c2.write(f"High-traffic hours: **{to_windows(res['peak_hours'])}**")
    top_n = st.slider("Routes shown in the route-by-hour heatmap", min_value=10, max_value=80, value=40, step=5)
    heat = res["route_hour"].pivot_table(index="route_id", columns="hour", values="stop_events", fill_value=0)
    heat = heat.loc[heat.sum(axis=1).nlargest(top_n).index]
    heat.index = heat.index.astype(str)
    st.plotly_chart(px.imshow(heat, aspect="auto", color_continuous_scale="YlOrRd",
                              labels=dict(x="Hour", y="Route", color="Stop events"),
                              title="Busiest routes by hour"), use_container_width=True)

with tab_clusters:
    st.write(f"KMeans found **{mt['best_k']} route groups** (silhouette {mt['kmeans_silhouette']:.2f}). "
             f"DBSCAN marks **{mt['dbscan_outliers']} routes as outliers** that fit no group.")
    prof = df.groupby("cluster_name").agg(routes=("route_uid", "size"), trips_per_hr=("trips_per_hr", "mean"),
                                          route_km=("route_km", "mean"), stops=("n_unique_stops", "mean"),
                                          peak_share=("peak_share", "mean"), overlap=("max_overlap", "mean"),
                                          load_ratio=("load_ratio", "mean"))
    st.dataframe(prof.round(2), use_container_width=True)
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.scatter(df, x="pc1", y="pc2", color="cluster_name", hover_name="route_long_name",
                               title="Route clusters (2D view)"), use_container_width=True)
    c2.plotly_chart(px.line(mt["ks"], x="k", y="silhouette", markers=True, title="Choosing the number of clusters"),
                    use_container_width=True)
    palette = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf"]
    codes = {n: palette[i % len(palette)] for i, n in enumerate(sorted(df["cluster_name"].unique()))}
    m = base_map(df["centroid_lat"].median(), df["centroid_lon"].median())
    for _, r in df.iterrows():
        folium.CircleMarker([r["centroid_lat"], r["centroid_lon"]], radius=3, color=codes[r["cluster_name"]], fill=True,
                            tooltip=f"{r['route_long_name']} | {r['cluster_name']}").add_to(m)
    show_map(m, height=450)
    st.caption("Colours: " + " | ".join(codes))
    with st.expander("Outlier routes (DBSCAN)"):
        st.dataframe(df[df["is_outlier"]][SHOW_COLS].round(2), use_container_width=True)

with tab_pred:
    c = st.columns(5)
    c[0].metric("Accuracy (3 classes)", f"{mt['acc3']:.1%}")
    c[1].metric("Macro F1", f"{mt['f1_3']:.2f}")
    c[2].metric("ROC-AUC", f"{mt['auc3']:.2f}")
    c[3].metric("Accuracy (all routes, out-of-fold)", f"{mt['oof_acc3']:.1%}")
    c[4].metric("Accuracy: overcrowded vs underutilized", f"{mt['acc2']:.1%}")
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(mt["comparison"], x="cv_accuracy", y="model", orientation="h",
                           title="Model comparison (cross-validated accuracy)"), use_container_width=True)
    c2.plotly_chart(px.imshow(mt["confusion"], text_auto=True, color_continuous_scale="Blues",
                              labels=dict(x="Predicted", y="Actual"), title="Confusion matrix (validation routes)"),
                    use_container_width=True)
    imp = pd.DataFrame({"feature": mt["importance"].index, "importance": mt["importance"].values})
    st.plotly_chart(px.bar(imp, x="importance", y="feature", orientation="h",
                           title="What drives the prediction (feature importance)"), use_container_width=True)
    kinds = st.multiselect("Show", ["overcrowded", "underutilized", "balanced / uncertain"],
                           default=["overcrowded", "underutilized"])
    text = st.text_input("Search route name", value="")
    view = df[df["problem_type"].isin(kinds)]
    if text:
        view = view[view["route_long_name"].astype(str).str.contains(text, case=False)]
    prob_cols = ["p_underutilized", "p_balanced", "p_overcrowded"]
    st.dataframe(view.sort_values("inefficiency_score", ascending=False)[SHOW_COLS[:2] + ["problem_type"] + prob_cols].round(2),
                 use_container_width=True)
    if is_planner:
        st.download_button("Download predictions (CSV)", view[SHOW_COLS + prob_cols].to_csv(index=False), "predictions.csv")

with tab_scen:
    st.write("Pick another objective in the sidebar (or choose Custom) to test other scenarios.")
    st.dataframe(impact.round(2), use_container_width=True)
    c1, c2 = st.columns(2)
    ext = impact.iloc[1:3].melt(id_vars="metric", value_vars=["before", "after"], var_name="network", value_name="routes")
    c1.plotly_chart(px.bar(ext, x="metric", y="routes", color="network", barmode="group",
                           title="Routes at the extremes"), use_container_width=True)
    loads = pd.concat([pd.DataFrame({"load": np.log1p(opt["load_ratio"]), "network": "Current"}),
                       pd.DataFrame({"load": np.log1p(opt["new_load_ratio"].dropna()), "network": "Optimised"})])
    c2.plotly_chart(px.histogram(loads, x="load", color="network", barmode="overlay", opacity=0.6, nbins=60,
                                 title="Load per route (log scale)"), use_container_width=True)
    st.caption(f"Bus trips added per day: {summary['added']:,.0f} | removed: {summary['removed']:,.0f}. "
               "Simulation: a merged route's riders move to its partner, and a split route keeps the same buses "
               "with double the frequency on each half.")
    actions = st.multiselect("Action", sorted(opt["action"].unique()),
                             default=[a for a in opt["action"].unique() if a != "Keep as is"])
    sug = opt[opt["action"].isin(actions)].sort_values("inefficiency_score", ascending=False)
    cols = ["route_uid", "route_long_name", "action", "suggestion", "trips_per_hr", "new_trips_per_hr", "inefficiency_score"]
    st.dataframe(sug[cols].round(2), use_container_width=True)
    if is_planner:
        st.download_button("Download recommendations (CSV)", sug[cols].to_csv(index=False), "recommendations.csv")

with tab_about:
    st.markdown("""
### How it works
1. **Features:** route length, number of stops, frequency, peak-hour share, overlap with other routes, stop connectivity and location.
2. **Clustering:** KMeans (number of groups chosen by silhouette score) and DBSCAN (outlier routes).
3. **Classification:** Random Forest (XGBoost is compared when installed) predicts underutilized, balanced or overcrowded.
   Every route is scored out-of-fold, so no route is predicted by a model that saw it or its UP/DOWN twin.
4. **Optimisation:** rules turn predictions into merge, split or frequency suggestions, then simulate the new network.

### Limitations
- GTFS has no passenger counts, fleet or cost data. Demand and load are estimated from stop activity.
- The time-of-day filter changes the hourly charts and the headway figure. The timetable is the same every day, so there is no date filter.
- The three classes are thirds of the load estimate, so the middle class is hard to separate. The two-class model
  (overcrowded vs underutilized) is more accurate.
- Optimisation results are simulations and need real ridership data to confirm.
""")
