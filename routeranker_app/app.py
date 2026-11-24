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
PAGES = ["Home", "Executive Dashboard", "Data Audit", "Route Explorer", "Model Intelligence", "Route Clustering",
         "Overlap Analysis", "Timetable Intelligence", "Optimization Simulator", "Recommendation Center", "Reports & Docs"]
SHOW_COLS = ["route_uid", "route_long_name", "agency_id", "cluster_name", "problem_type", "inefficiency_score",
             "trips_per_hr", "route_km", "n_unique_stops", "max_overlap"]

st.markdown("""<style>
.card-title{font-size:0.78rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:inherit;margin:0 0 .3rem 0}
.kpi-cell{position:relative;height:104px;margin-bottom:.6rem;--kbg:#ffffff;--kfg:#31333f}
@media (prefers-color-scheme: dark){.kpi-cell{--kbg:#1a1c24;--kfg:#fafafa}}
.kpi-cell.light{--kbg:#ffffff;--kfg:#31333f}
.kpi-cell.dark{--kbg:#1a1c24;--kfg:#fafafa}
.kpi{position:absolute;top:0;left:0;right:0;min-height:104px;box-sizing:border-box;padding:10px 14px;
  border:1px solid rgba(128,128,128,.4);border-radius:10px;overflow:hidden;transition:box-shadow .15s}
.kpi-label{font-size:.82rem;opacity:.75;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi-value{font-size:1.6rem;font-weight:600;line-height:1.4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi-delta{font-size:.8rem}
.kpi:hover,.kpi:focus{z-index:60;overflow:visible;background:var(--kbg);color:var(--kfg);box-shadow:0 6px 20px rgba(0,0,0,.4)}
.kpi:hover .kpi-label,.kpi:hover .kpi-value,.kpi:focus .kpi-label,.kpi:focus .kpi-value{white-space:normal;overflow:visible;text-overflow:clip}
</style>""", unsafe_allow_html=True)

try:                                                       # follow the active Streamlit theme when it is known
    THEME = st.context.theme.type
except Exception:
    THEME = ""
THEME = THEME if THEME in ("light", "dark") else ""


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
        elif labels and n < 12:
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
    tab_in, tab_up = st.tabs(["Sign in", "Create account"])
    with tab_in:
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
    with tab_up:
        st.caption("New accounts are Viewers: they can see the results but cannot load data, use Custom settings or download files. "
                   "A planner can change a role later.")
        with st.form("signup"):
            su = st.text_input("Choose a username")
            sp1 = st.text_input("Choose a password", type="password")
            sp2 = st.text_input("Confirm the password", type="password")
            code = st.text_input("Registration code", type="password") if auth.signup_code_required() else ""
            registered = st.form_submit_button("Create account")
        if registered:
            err = "Passwords do not match." if sp1 != sp2 else auth.register(su, sp1, code)
            if err:
                st.error(err)
            else:
                st.success("Account created. Open the Sign in tab to log in.")
    st.stop()


user = st.session_state.get("user")
if not user:
    login_screen()
role = user["role"]
is_planner = role == "planner"


# ----------------------------------------------------------------------------- extra helpers
def kpi(col, label, value, delta=None, inverse=True):
    """Compact card. Long text is cut short; hover (or tap) the card to see all of it."""
    label, value = str(label), str(value)
    delta_html = ""
    if delta:
        down = str(delta).strip().startswith("-")
        good = down if inverse else None                       # lower is better for load, routes and imbalance
        color = "#09ab3b" if good else ("#d62728" if good is False else "inherit")
        delta_html = f"<div class='kpi-delta' style='color:{color}'>{'▼' if down else '▲'} {html_lib.escape(str(delta).lstrip('+-'))}</div>"
    tip = html_lib.escape(f"{label}: {value}", quote=True)
    with col:
        st.markdown(f"<div class='kpi-cell {THEME}'><div class='kpi' tabindex='0' title='{tip}'>"
                    f"<div class='kpi-label'>{html_lib.escape(label)}</div><div class='kpi-value'>{html_lib.escape(value)}</div>"
                    f"{delta_html}</div></div>", unsafe_allow_html=True)


def route_line(m, pts, color, width=5):
    coords = pts[["stop_lat", "stop_lon"]].values.tolist()
    folium.PolyLine(coords, color="white", weight=width + 3, opacity=0.85).add_to(m)
    folium.PolyLine(coords, color=color, weight=width, opacity=0.95).add_to(m)
    return coords


def pair_map(id_a, id_b, name_a, name_b, res):
    """Two overlapping routes on one map, with the stops they share marked in green."""
    rep = res["rep_stops"]
    a = rep[rep["route_id"] == id_a].sort_values("stop_sequence")
    b = rep[rep["route_id"] == id_b].sort_values("stop_sequence")
    both = pd.concat([a, b])
    m = base_map(both["stop_lat"].mean(), both["stop_lon"].mean(), 12, stop_zoom=99)
    for pts, color, name in [(a, "#1f77b4", name_a), (b, "#ff7f0e", name_b)]:
        coords = route_line(m, pts, color)
        folium.Marker(coords[len(coords) // 2], icon=folium.DivIcon(
            html=f"<div class='route-label'>{html_lib.escape(str(name))}</div>", icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)
    shared = set(a["stop_name"]) & set(b["stop_name"])
    for s in a[a["stop_name"].isin(shared)].itertuples():
        folium.CircleMarker([s.stop_lat, s.stop_lon], radius=4, color="#0a0", fill=True, fill_color="#3c3", fill_opacity=1,
                            tooltip=str(s.stop_name)).add_to(m)
    m.fit_bounds([[both["stop_lat"].min(), both["stop_lon"].min()], [both["stop_lat"].max(), both["stop_lon"].max()]])
    return m


def map_controls():
    c1, c2 = st.columns([2, 1])
    c1.radio("Map style", ["Satellite", "Street", "Light"], horizontal=True, key="map_style")
    c2.checkbox("Show names", value=True, key="map_labels")


ARCH_DOT = """digraph G { rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#1f3a5f", fontcolor="white", fontname="Helvetica", fontsize=11, margin="0.18,0.1"];
  edge [color="#8a94a6"];
  A [label="GTFS files\\nroutes, trips, stop_times,\\nstops, calendar"]; B [label="Data audit\\nand cleaning"];
  C [label="Feature\\nengineering"]; D [label="KMeans + DBSCAN\\nroute clustering"];
  E [label="Random Forest + XGBoost\\nroute classification"]; F [label="Optimisation rules\\nmerge, split, frequency"];
  G [label="Streamlit dashboard\\nlogin: planner / viewer", fillcolor="#2b7a78"];
  A -> B -> C; C -> D; C -> E; D -> F; E -> F; F -> G; }"""


# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("🚌 RouteRanker")
st.sidebar.caption(f"Signed in as **{user['username']}** ({role})")
if st.sidebar.button("Log out"):
    st.session_state.pop("user", None)
    st.rerun()
page = st.sidebar.radio("Navigate", PAGES)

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

folder, city_name = st.session_state.get("folder"), st.session_state.get("city")
if not folder:
    shared = auth.load_active_dataset()                       # dataset a planner loaded earlier
    if shared:
        folder, city_name = shared["folder"], shared["city"]

res = None
if folder:
    try:
        res = analyse(folder, city_name)
    except Exception as exc:                        # bad or incomplete GTFS data
        st.error(f"Could not analyse this data: {exc}")
        st.stop()

# ----------------------------------------------------------------------------- scenario controls and optimisation
route_box = st.sidebar.container()                   # route selection, filled on the Executive Dashboard
if res is not None:
    if page == "Executive Dashboard":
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
    row = impact.set_index("metric")

if is_planner:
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
        st.markdown("**Change a role**")
        role_user = st.selectbox("Account", list(auth.list_users()), key="role_user")
        role_new = st.selectbox("New role", ["viewer", "planner"], key="role_new")
        if st.button("Change role"):
            err = auth.set_role(role_user, role_new)
            if err:
                st.error(err)
            else:
                st.success("Role changed.")
                st.rerun()

if page != "Home" and res is None:
    st.title(f"🚌 {page}")
    st.info("No data has been loaded yet. " + ("Open **Data** in the sidebar, choose the GTFS folder and click **Run analysis**."
                                                if is_planner else "Ask a planner to load a dataset, then refresh this page."))
    st.stop()

# ============================================================================= HOME
if page == "Home":
    st.title("🚌 RouteRanker")
    st.subheader("AI-powered public transit route optimisation")
    with st.container(border=True):
        st.markdown("**Project briefing.** RouteRanker reads a city's GTFS timetable data, checks its quality, builds a profile for "
                    "every bus route, groups similar routes, predicts which routes are overcrowded or underutilized and suggests "
                    "merging, splitting or changing the frequency of routes. It then simulates the new network, so planners can "
                    "test ideas before touching a real timetable.")
    if res is not None:
        k = st.columns(4)
        kpi(k[0], "Routes", f"{len(res['route_df']):,}")
        kpi(k[1], "Stops", f"{res['n_stops']:,}")
        kpi(k[2], "Trips", f"{res['n_trips']:,}")
        kpi(k[3], "Dataset", str(city_name))
    st.subheader("What it can do")
    c = st.columns(3)
    for col, title, text in [
            (c[0], "GTFS ingestion and audit", "A data quality audit on every upload: broken links between files, bad coordinates, "
             "bad times, duplicates and calendar checks. See the Data Audit page."),
            (c[1], "Machine learning pipeline", "KMeans and DBSCAN group routes. Random Forest (compared with XGBoost and Logistic "
             "Regression) predicts route performance, and every route is scored by a model that never saw it."),
            (c[2], "Optimisation simulator", "Merge, split and frequency suggestions with a before/after comparison, "
             "plus service gap and overlap analysis.")]:
        with col:
            with st.container(border=True):
                card_title(title)
                st.write(text)
    st.subheader("How the system works")
    st.graphviz_chart(ARCH_DOT)
    if res is None:
        st.info("To start, " + ("open **Data** in the sidebar, choose the folder with the GTFS files and click **Run analysis**."
                               if is_planner else "ask a planner to load a dataset."))
    st.caption("Use **Navigate** in the sidebar to open the other pages.")

# ============================================================================= EXECUTIVE DASHBOARD
elif page == "Executive Dashboard":
    with route_box:
        st.subheader("Route selection")
        labels = {"All flagged routes": None}
        for _, r in opt.sort_values("inefficiency_score", ascending=False).iterrows():
            labels[f"{r['route_long_name']} | {r['route_uid']}"] = r["route_uid"]
        choice = st.selectbox("Route", list(labels))
    selected = None if labels[choice] is None else opt[opt["route_uid"] == labels[choice]].iloc[0]

    st.title("🚌 Executive Dashboard")
    rh = res["route_hour"].assign(headway=lambda d: 60 / d["n_buses"])
    net_headway = rh.groupby("hour")["headway"].mean().reset_index()
    window_headway = net_headway[net_headway["hour"].between(h0, h1)]["headway"].mean()
    act_n = int((~opt["action"].isin(["Keep as is"])).sum())

    k = st.columns(4)
    kpi(k[0], "Total routes", f"{len(opt):,}")
    kpi(k[1], f"Avg headway ({h0:02d}:00-{h1:02d}:00)", f"{window_headway:.0f} min")
    kpi(k[2], "Routes with a suggestion", f"{act_n:,}")
    kpi(k[3], "Bus trips per day (optimised)", f"{row.iloc[5]['after']:,.0f}", f"{row.iloc[5]['change_%']:.1f}%", inverse=False)

    left, right = st.columns([2, 1])
    with left:
        with st.container(border=True):
            card_title("Optimised network map")
            map_controls()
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

# ============================================================================= DATA AUDIT
elif page == "Data Audit":
    st.title("🧪 Data Audit")
    audit = res["audit"]
    k = st.columns(4)
    kpi(k[0], "Checks run", len(audit))
    kpi(k[1], "Passed", int((audit["Status"] == "Pass").sum()))
    kpi(k[2], "Warnings", int((audit["Status"] == "Warning").sum()))
    kpi(k[3], "Failed", int((audit["Status"] == "Fail").sum()))
    st.dataframe(audit, use_container_width=True, hide_index=True)
    st.caption("Warnings are not errors: empty columns are dropped, duplicate rows are removed and the analysis continues. "
               "A calendar that is the same every day means weekday and weekend patterns cannot be compared.")
    c1, c2 = st.columns(2)
    agencies = opt["agency_id"].value_counts().reset_index()
    c1.plotly_chart(px.bar(agencies, x="agency_id", y="count", title="Routes per agency"), use_container_width=True)
    c2.plotly_chart(px.histogram(opt, x="n_trips", nbins=50, title="Trips per route"), use_container_width=True)
    st.subheader("Cleaned dataset")
    st.write(f"{len(opt):,} routes, {res['n_stops']:,} stops and {res['n_trips']:,} trips are used for the analysis.")

# ============================================================================= ROUTE EXPLORER
elif page == "Route Explorer":
    st.title("🔎 Route Explorer")
    ranked = opt.sort_values("inefficiency_score", ascending=False)
    options = {f"{r.route_long_name} | {r.route_uid}": r.route_uid for r in ranked.itertuples()}
    pick = st.selectbox("Search or choose a route", list(options))
    r = opt[opt["route_uid"] == options[pick]].iloc[0]
    k = st.columns(5)
    kpi(k[0], "Length", f"{r['route_km']:.1f} km")
    kpi(k[1], "Stops", f"{int(r['n_unique_stops'])}")
    kpi(k[2], "Trips per hour", f"{r['trips_per_hr']:.1f}")
    kpi(k[3], "Wait between buses", f"{r['headway_min']:.0f} min")
    kpi(k[4], "Overlap with another route", f"{r['max_overlap']:.0%}")
    st.success(f"**Suggestion:** {r['suggestion']}") if r["action"] != "Keep as is" else st.info("No change suggested for this route.")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            card_title("Predicted performance")
            probs = pd.DataFrame({"class": core.ORDER, "probability": [r["p_underutilized"], r["p_balanced"], r["p_overcrowded"]]})
            st.plotly_chart(px.bar(probs, x="probability", y="class", orientation="h", range_x=[0, 1]), use_container_width=True)
    with c2:
        with st.container(border=True):
            card_title("Buses per hour on this route")
            rhr = res["route_hour"][res["route_hour"]["route_id"] == r["route_id"]]
            st.plotly_chart(px.bar(rhr, x="hour", y="n_buses"), use_container_width=True)

    with st.container(border=True):
        card_title("Why this prediction? (how much each feature pushes the probability)")
        idx = res["route_df"].index[res["route_df"]["route_uid"] == r["route_uid"]][0]
        label, _, imp = core.explain_route(mt["model3"], res["route_df"][core.BASE], idx)
        imp = imp.assign(direction=np.where(imp["impact"] >= 0, "pushes towards the prediction", "pushes away from it"))
        st.plotly_chart(px.bar(imp, x="impact", y="feature", orientation="h", color="direction",
                               color_discrete_map={"pushes towards the prediction": "#d62728", "pushes away from it": "#1f77b4"}),
                        use_container_width=True)
        st.caption(f"Predicted class: **{label}**. Each feature is replaced by its typical value, and the bar shows how much the "
                   "probability of the predicted class drops. This is a simple what-if explanation, not SHAP.")

    with st.container(border=True):
        card_title("Route on the map")
        map_controls()
        show_map(network_map(opt, res, r, labels=st.session_state.get("map_labels", True)), height=520)
        with st.expander("Stops on this route, in order"):
            sl = res["rep_stops"][res["rep_stops"]["route_id"] == r["route_id"]].sort_values("stop_sequence")
            st.dataframe(sl[["stop_sequence", "stop_name"]].rename(columns={"stop_sequence": "No.", "stop_name": "Stop name"}),
                         use_container_width=True, hide_index=True)
    pr = res["overlap_pairs"]
    mine = pr[(pr["route_a"] == r["route_id"]) | (pr["route_b"] == r["route_id"])].sort_values("overlap", ascending=False).head(5)
    if len(mine):
        st.subheader("Routes sharing most of its stops")
        mine = mine.assign(other=np.where(mine["route_a"] == r["route_id"], mine["name_b"], mine["name_a"]))
        st.dataframe(mine[["other", "overlap"]].rename(columns={"other": "Route", "overlap": "Shared stops"}).round(2),
                     use_container_width=True, hide_index=True)

# ============================================================================= MODEL INTELLIGENCE
elif page == "Model Intelligence":
    st.title("🧠 Model Intelligence")
    k = st.columns(5)
    kpi(k[0], "Accuracy (3 classes)", f"{mt['acc3']:.1%}")
    kpi(k[1], "Macro F1", f"{mt['f1_3']:.2f}")
    kpi(k[2], "ROC-AUC", f"{mt['auc3']:.2f}")
    kpi(k[3], "Accuracy (all routes, out-of-fold)", f"{mt['oof_acc3']:.1%}")
    kpi(k[4], "Accuracy: overcrowded vs underutilized", f"{mt['acc2']:.1%}")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            card_title("Model comparison (cross-validated accuracy)")
            st.plotly_chart(px.bar(mt["comparison"], x="cv_accuracy", y="model", orientation="h"), use_container_width=True)
    with c2:
        with st.container(border=True):
            card_title("Confusion matrix (validation routes)")
            st.plotly_chart(px.imshow(mt["confusion"], text_auto=True, color_continuous_scale="Blues",
                                      labels=dict(x="Predicted", y="Actual")), use_container_width=True)
    with st.container(border=True):
        card_title("What drives the prediction (feature importance)")
        imp = pd.DataFrame({"feature": mt["importance"].index, "importance": mt["importance"].values})
        st.plotly_chart(px.bar(imp, x="importance", y="feature", orientation="h"), use_container_width=True)
    with st.container(border=True):
        card_title("Model card")
        st.markdown(f"""
- **Task:** predict whether a route is underutilized, balanced or overcrowded. The classes are thirds of an estimated load
  (demand divided by trips per hour), so they show relative pressure between routes.
- **Models compared:** Logistic Regression, Random Forest and XGBoost (when installed) against a random-guess baseline.
- **Honest scoring:** UP and DOWN versions of one route are kept on the same side of every split, and every route is predicted
  by a model that never saw it.
- **Why 3 classes score about {mt['acc3']:.0%}:** the balanced class is only the middle third of a continuous score, with no clear edge.
  Leaving it out, overcrowded vs underutilized reaches about {mt['acc2']:.0%} ({mt['clear_share']:.0%} of routes).
- **Not used as inputs:** trips per hour, trip count, headway and demand, because the label is computed from them.
""")

# ============================================================================= ROUTE CLUSTERING
elif page == "Route Clustering":
    st.title("🧩 Route Clustering")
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
    st.subheader("Where each cluster runs")
    palette = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf"]
    codes = {n: palette[i % len(palette)] for i, n in enumerate(sorted(df["cluster_name"].unique()))}
    map_controls()
    m = base_map(df["centroid_lat"].median(), df["centroid_lon"].median())
    for _, r in df.iterrows():
        folium.CircleMarker([r["centroid_lat"], r["centroid_lon"]], radius=3, color=codes[r["cluster_name"]], fill=True,
                            tooltip=f"{r['route_long_name']} | {r['cluster_name']}").add_to(m)
    show_map(m, height=480)
    st.caption("Colours: " + " | ".join(codes))
    cl = st.selectbox("Routes in a cluster", sorted(df["cluster_name"].unique()))
    st.dataframe(df[df["cluster_name"] == cl][SHOW_COLS].round(2), use_container_width=True)
    with st.expander("Outlier routes (DBSCAN)"):
        st.dataframe(df[df["is_outlier"]][SHOW_COLS].round(2), use_container_width=True)

# ============================================================================= OVERLAP ANALYSIS
elif page == "Overlap Analysis":
    st.title("🔀 Overlap Analysis")
    st.write("Two routes overlap when they share most of their stops. Heavy overlap with low use points to routes that could be merged.")
    pairs = res["overlap_pairs"].copy()
    pairs["same_route"] = core._family(pairs["name_a"]) == core._family(pairs["name_b"])
    c1, c2 = st.columns(2)
    min_ov = c1.slider("Minimum shared stops", min_value=0.8, max_value=1.0, value=0.8, step=0.01)
    hide_twins = c2.checkbox("Hide UP/DOWN pairs of the same route", value=True)
    view = pairs[pairs["overlap"] >= min_ov]
    if hide_twins:
        view = view[~view["same_route"]]
    k = st.columns(3)
    kpi(k[0], "Overlapping pairs", f"{len(view):,}")
    kpi(k[1], "Routes involved", f"{len(set(view['route_a']) | set(view['route_b'])):,}")
    kpi(k[2], "Share of the network", f"{len(set(view['route_a']) | set(view['route_b'])) / len(df):.0%}")
    st.plotly_chart(px.histogram(df, x="max_overlap", nbins=40, title="Highest overlap each route has with another route"),
                    use_container_width=True)
    view = view.sort_values("overlap", ascending=False)
    st.dataframe(view[["name_a", "name_b", "overlap"]].rename(columns={"name_a": "Route A", "name_b": "Route B", "overlap": "Shared stops"}).round(2),
                 use_container_width=True, hide_index=True)
    if len(view):
        top = view.head(200)
        names = {f"{p.name_a} + {p.name_b} ({p.overlap:.0%})": p for p in top.itertuples()}
        choice = st.selectbox("Show a pair on the map", list(names))
        p = names[choice]
        map_controls()
        show_map(pair_map(p.route_a, p.route_b, p.name_a, p.name_b, res), height=500)
        st.caption("Blue and orange are the two routes. Green dots are the stops they share.")

# ============================================================================= TIMETABLE INTELLIGENCE
elif page == "Timetable Intelligence":
    st.title("⏱️ Timetable Intelligence")
    st.write(f"High-traffic hours: **{to_windows(res['peak_hours'])}**")
    c1, c2 = st.columns(2)
    hourly = res["hourly"].assign(window=lambda d: np.where(d["hour"].isin(res["peak_hours"]), "High traffic", "Normal"))
    c1.plotly_chart(px.bar(hourly, x="hour", y="stop_events", color="window",
                           color_discrete_map={"High traffic": "#d62728", "Normal": "#1f77b4"},
                           title="Bus service volume by hour"), use_container_width=True)
    c2.plotly_chart(px.line(res["hourly_by_agency"], x="hour", y="stop_events", color="agency_id", markers=True,
                            title="Service volume by agency"), use_container_width=True)
    top_n = st.slider("Routes shown in the route-by-hour heatmap", min_value=10, max_value=80, value=40, step=5)
    heat = res["route_hour"].pivot_table(index="route_id", columns="hour", values="stop_events", fill_value=0)
    heat = heat.loc[heat.sum(axis=1).nlargest(top_n).index]
    heat.index = heat.index.astype(str)
    st.plotly_chart(px.imshow(heat, aspect="auto", color_continuous_scale="YlOrRd",
                              labels=dict(x="Hour", y="Route", color="Stop events"), title="Busiest routes by hour"),
                    use_container_width=True)

    st.subheader("Service gaps in the busy hours")
    limit = st.slider("Longest acceptable wait between buses in busy hours (minutes)", min_value=5, max_value=60, value=30, step=5)
    gap = opt.merge(core.peak_headway(res["route_hour"], res["peak_hours"]), on="route_id")
    gap["peak_wait_after"] = gap["peak_headway_min"] * gap["trips_per_hr"] / gap["new_trips_per_hr"]     # retired routes become NaN
    before_n = int((gap["peak_headway_min"] > limit).sum())
    after_n = int((gap["peak_wait_after"] > limit).sum())
    k = st.columns(3)
    kpi(k[0], "Routes with a service gap today", f"{before_n:,}")
    kpi(k[1], "After the suggestions", f"{after_n:,}", f"{(after_n / max(before_n, 1) - 1) * 100:.0f}%")
    kpi(k[2], "Median busy-hour wait today", f"{gap['peak_headway_min'].median():.0f} min")
    st.plotly_chart(px.histogram(gap, x="peak_headway_min", nbins=40, title="Wait between buses in the busy hours (approximate)"),
                    use_container_width=True)
    worst = gap[gap["peak_headway_min"] > limit].sort_values("peak_headway_min", ascending=False)
    st.dataframe(worst[["route_uid", "route_long_name", "peak_headway_min", "peak_wait_after", "action"]].rename(
        columns={"peak_headway_min": "Busy-hour wait now (min)", "peak_wait_after": "After suggestions (min)"}).round(1).head(200),
        use_container_width=True, hide_index=True)
    st.caption("Wait = 60 divided by buses per hour, averaged over the busy hours. The 'after' value assumes the suggested "
               "frequency changes, so it is a simulation.")

# ============================================================================= OPTIMIZATION SIMULATOR
elif page == "Optimization Simulator":
    st.title("🎛️ Optimization Simulator")
    st.write("Choose an objective in the sidebar (or Custom, for planners) and watch the network change.")
    k = st.columns(4)
    kpi(k[0], "Overcrowded routes", int(row.iloc[1]["after"]), f"{row.iloc[1]['change_%']:.0f}%")
    kpi(k[1], "Underutilized routes", int(row.iloc[2]["after"]), f"{row.iloc[2]['change_%']:.0f}%")
    kpi(k[2], "Load imbalance", f"{row.iloc[3]['after']:.2f}", f"{row.iloc[3]['change_%']:.0f}%")
    kpi(k[3], "Bus trips per day", f"{row.iloc[5]['after']:,.0f}", f"{row.iloc[5]['change_%']:.1f}%", inverse=False)
    st.dataframe(impact.round(2), use_container_width=True, hide_index=True)
    c1, c2 = st.columns(2)
    ext = impact.iloc[1:3].melt(id_vars="metric", value_vars=["before", "after"], var_name="network", value_name="routes")
    c1.plotly_chart(px.bar(ext, x="metric", y="routes", color="network", barmode="group", title="Routes at the extremes"),
                    use_container_width=True)
    loads = pd.concat([pd.DataFrame({"load": np.log1p(opt["load_ratio"]), "network": "Current"}),
                       pd.DataFrame({"load": np.log1p(opt["new_load_ratio"].dropna()), "network": "Optimised"})])
    c2.plotly_chart(px.histogram(loads, x="load", color="network", barmode="overlay", opacity=0.6, nbins=60,
                                 title="Load per route (log scale)"), use_container_width=True)
    by_action = opt.groupby("action").agg(routes=("route_uid", "size"), trips_per_day_before=("trips_day_before", "sum"),
                                          trips_per_day_after=("trips_day_after", "sum")).reset_index()
    by_action["change"] = by_action["trips_per_day_after"] - by_action["trips_per_day_before"]
    st.subheader("What each action changes")
    st.dataframe(by_action.round(0), use_container_width=True, hide_index=True)
    st.caption(f"Bus trips added per day: {summary['added']:,.0f} | removed: {summary['removed']:,.0f}. "
               "Simulation: a merged route's riders move to its partner, and a split route keeps the same buses "
               "with double the frequency on each half.")
    t1, t2 = st.tabs(["Merge candidates", "Split candidates"])
    with t1:
        mg = opt[opt["action"] == "Merge"].sort_values("merge_overlap", ascending=False)
        st.dataframe(mg[["route_long_name", "partner_name", "merge_overlap", "trips_per_hr"]].rename(columns={
            "route_long_name": "Route retired", "partner_name": "Merged into", "merge_overlap": "Shared stops",
            "trips_per_hr": "Trips/hr"}).round(2), use_container_width=True, hide_index=True)
    with t2:
        sp = opt[opt["action"] == "Split"].sort_values("inefficiency_score", ascending=False)
        st.dataframe(sp[["route_long_name", "route_km", "mid_stop", "trips_per_hr", "new_trips_per_hr"]].rename(columns={
            "route_long_name": "Route", "route_km": "Length (km)", "mid_stop": "Split at", "trips_per_hr": "Trips/hr now",
            "new_trips_per_hr": "Trips/hr on each half"}).round(2), use_container_width=True, hide_index=True)

# ============================================================================= RECOMMENDATION CENTER
elif page == "Recommendation Center":
    st.title("✅ Recommendation Center")
    st.info("These suggestions support a decision. A planner must review each one, and savings are not guaranteed: "
            "demand is estimated and the impact is simulated.")
    c1, c2, c3 = st.columns([2, 1, 2])
    acts = c1.multiselect("Action", sorted(opt["action"].unique()), default=[a for a in opt["action"].unique() if a != "Keep as is"])
    min_score = c2.slider("Minimum confidence", min_value=0.34, max_value=1.0, value=0.5, step=0.05)
    text = c3.text_input("Search route name", value="")
    sug = opt[opt["action"].isin(acts) & (opt["inefficiency_score"] >= min_score)]
    if text:
        sug = sug[sug["route_long_name"].astype(str).str.contains(text, case=False)]
    sug = sug.sort_values("inefficiency_score", ascending=False)
    k = st.columns(4)
    kpi(k[0], "Recommendations shown", f"{len(sug):,}")
    kpi(k[1], "Increase frequency", int((sug["action"] == "Increase frequency").sum()))
    kpi(k[2], "Reduce frequency", int((sug["action"] == "Reduce frequency").sum()))
    kpi(k[3], "Split or merge", int(sug["action"].isin(["Split", "Merge"]).sum()))
    cols = ["route_uid", "route_long_name", "action", "suggestion", "trips_per_hr", "new_trips_per_hr", "inefficiency_score"]
    st.dataframe(sug[cols].round(2), use_container_width=True, hide_index=True)
    if is_planner:
        st.download_button("Download recommendations (CSV)", sug[cols].to_csv(index=False), "recommendations.csv")
    st.subheader("Top 5 per action")
    tabs = st.tabs(["Increase frequency", "Reduce frequency", "Split", "Merge"])
    for tab, a in zip(tabs, ["Increase frequency", "Reduce frequency", "Split", "Merge"]):
        with tab:
            st.dataframe(opt[opt["action"] == a].nlargest(5, "inefficiency_score")[["route_long_name", "suggestion", "inefficiency_score"]].round(2),
                         use_container_width=True, hide_index=True)

# ============================================================================= REPORTS & DOCS
elif page == "Reports & Docs":
    st.title("📄 Reports & Docs")
    st.subheader("System architecture")
    st.graphviz_chart(ARCH_DOT)
    st.markdown("""
- **core.py** runs the analysis (audit, features, clustering, classification, optimisation).
- **auth.py** handles the login (planner and viewer roles, hashed passwords).
- **app.py** is this interface. There is no separate server or database.
""")
    st.subheader("Model outcomes")
    st.dataframe(pd.DataFrame([
        {"Model": "KMeans", "Result": f"{mt['best_k']} clusters, silhouette {mt['kmeans_silhouette']:.2f}"},
        {"Model": "DBSCAN", "Result": f"{mt['dbscan_outliers']} outlier routes, silhouette {mt['dbscan_silhouette']:.2f} (without outliers)"},
        {"Model": "Random Forest, 3 classes", "Result": f"accuracy {mt['acc3']:.1%}, macro F1 {mt['f1_3']:.2f}, ROC-AUC {mt['auc3']:.2f}"},
        {"Model": "Random Forest, overcrowded vs underutilized", "Result": f"accuracy {mt['acc2']:.1%} on {mt['clear_share']:.0%} of routes"}]),
        use_container_width=True, hide_index=True)
    st.subheader("Deployment recommendations")
    st.markdown("""
1. **Demo or pilot:** run the app on one server with at least 4 to 8 GB of memory. Free hosting tiers (about 1 GB) are too small for a city like Delhi.
2. **Precompute:** run the analysis as a scheduled job and let the dashboard read the saved results, so pages load fast and memory stays low.
3. **Security:** serve the app over HTTPS, keep accounts in a real user database or a single sign-on service, and create the first planner from a secret setting instead of a setup page.
4. **Data:** automate GTFS imports with the same audit, keep raw data out of Git, and add the other cities one folder at a time.
5. **Accuracy:** replace the estimated demand with real ridership (ticket machine or smart card counts) and measure a pilot on a few routes before changing the whole network.
""")
    st.subheader("Limitations")
    st.markdown("""
- GTFS has no passenger counts, so demand and load are estimates.
- The three classes are thirds of an estimated score, so the middle class is hard to predict.
- Optimisation results are simulations and need real ridership data to confirm.
- The login is demo-level: it needs HTTPS and a proper user database before real use.
""")
    if is_planner:
        st.subheader("Downloads")
        d1, d2, d3 = st.columns(3)
        d1.download_button("Data audit (CSV)", res["audit"].to_csv(index=False), "data_audit.csv")
        d2.download_button("Impact summary (CSV)", impact.to_csv(index=False), "impact_summary.csv")
        d3.download_button("All recommendations (CSV)", opt[["route_uid", "route_long_name", "action", "suggestion"]].to_csv(index=False),
                           "all_recommendations.csv")
