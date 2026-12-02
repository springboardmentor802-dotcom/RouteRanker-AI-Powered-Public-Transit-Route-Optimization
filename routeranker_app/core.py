"""RouteRanker core engine: GTFS -> route features -> clustering -> classification -> optimisation.

No Streamlit code lives here, so every function can be tested and reused from a notebook.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.base import clone
from sklearn.cluster import DBSCAN, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, davies_bouldin_score,
                             f1_score, roc_auc_score, silhouette_score)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, cross_validate
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

try:
    from xgboost import XGBClassifier
except ImportError:                      # the dashboard still works without XGBoost
    XGBClassifier = None

RANDOM_STATE = 42
REQUIRED = ["routes", "trips", "stop_times", "stops", "calendar"]
ORDER = ["underutilized", "balanced", "overcrowded"]
NET = ["conn_mean", "conn_max", "conn_median", "conn_std", "hub_share", "shared_share", "events_p90", "events_max"]
BASE = ["route_km", "n_unique_stops", "span_hr", "peak_share", "max_overlap", "stop_spacing_km",
        "stops_per_km", "dist_center_km", "north_km", "east_km", "agency_DTC"]
LOG = ["route_km", "n_unique_stops", "stops_per_km", "stop_spacing_km", "dist_center_km",
       "conn_mean", "conn_max", "conn_median", "conn_std", "events_p90", "events_max"]
CLUSTER_FEATURES = ["trips_per_hr", "route_km", "n_unique_stops", "demand_proxy", "peak_share", "max_overlap", "span_hr"]
CLUSTER_LOG = ["trips_per_hr", "route_km", "n_unique_stops", "demand_proxy"]


# ----------------------------------------------------------------------------- loading
def load_gtfs(folder):
    folder = Path(folder)
    missing = [f for f in REQUIRED if not (folder / f"{f}.txt").exists()]
    if missing:
        raise FileNotFoundError("Missing GTFS files: " + ", ".join(m + ".txt" for m in missing))
    gtfs, info = {}, {}
    for name in REQUIRED:
        df = pd.read_csv(folder / f"{name}.txt", low_memory=False)
        df.columns = df.columns.str.strip()
        info[name] = dict(rows=len(df), empty_columns=[c for c in df.columns if df[c].isna().all()],
                          duplicates=int(df.duplicated().sum()))
        df = df.dropna(axis=1, how="all").drop_duplicates()
        key = {"routes": "route_id", "trips": "trip_id", "stops": "stop_id"}.get(name)
        info[name]["duplicate_ids"] = 0
        if key and key in df.columns:                                   # the same id twice would multiply every join
            info[name]["duplicate_ids"] = int(df.duplicated(key).sum())
            df = df.drop_duplicates(key, keep="first")
        gtfs[name] = df
    gtfs["_info"] = info                      # what the data audit page reports
    return gtfs


def audit_gtfs(gtfs):
    """Data quality checks on the loaded GTFS files. Returns a table: Check, Result, Status."""
    info = gtfs["_info"]
    routes, trips, stops, st, cal = (gtfs[k] for k in ["routes", "trips", "stops", "stop_times", "calendar"])
    rows = []

    def add(check, result, ok, warn=False):
        rows.append({"Check": check, "Result": result, "Status": "Pass" if ok else ("Warning" if warn else "Fail")})

    add("Required files present", ", ".join(f"{k}.txt" for k in REQUIRED), True)
    add("Rows loaded", "; ".join(f"{k} {v['rows']:,}" for k, v in info.items()), True)
    empties = {k: v["empty_columns"] for k, v in info.items() if v["empty_columns"]}
    add("Empty columns (dropped)", "; ".join(f"{k}: {', '.join(v)}" for k, v in empties.items()) or "none", not empties, warn=True)
    dups = {k: v["duplicates"] for k, v in info.items() if v["duplicates"]}
    add("Duplicate rows (removed)", "; ".join(f"{k} {v:,}" for k, v in dups.items()) or "none", not dups, warn=True)
    dup_ids = {k: v["duplicate_ids"] for k, v in info.items() if v.get("duplicate_ids")}
    add("Duplicate IDs in routes, trips or stops (first kept)", "; ".join(f"{k} {v:,}" for k, v in dup_ids.items()) or "none",
        not dup_ids, warn=True)
    n = int((~trips["route_id"].isin(routes["route_id"])).sum())
    add("Trips pointing to a missing route", f"{n:,}", n == 0)
    n = int((~st["trip_id"].isin(trips["trip_id"])).sum())
    add("Stop times pointing to a missing trip", f"{n:,}", n == 0)
    n = int((~st["stop_id"].isin(stops["stop_id"])).sum())
    add("Stop times pointing to a missing stop", f"{n:,}", n == 0)
    if "service_id" in trips.columns and "service_id" in cal.columns:
        n = int((~trips["service_id"].isin(cal["service_id"])).sum())
        add("Trips pointing to a missing calendar service", f"{n:,}", n == 0)
    n = int((~(stops["stop_lat"].between(8, 37) & stops["stop_lon"].between(68, 98))).sum())
    add("Stops outside India's bounds", f"{n:,}", n == 0)
    pattern = r"^\d{1,3}:\d{2}:\d{2}$"
    n = int((~(st["arrival_time"].astype(str).str.match(pattern) & st["departure_time"].astype(str).str.match(pattern))).sum())
    add("Stop times with a bad time format", f"{n:,}", n == 0)
    n = int((st.groupby("trip_id")["stop_id"].transform("size") < 2).sum())
    add("Trips with fewer than 2 stops", f"{n:,}", n == 0)
    n = int((~stops["stop_id"].isin(st["stop_id"])).sum())
    add("Stops never served by a bus", f"{n:,}", n == 0, warn=True)
    days = [d for d in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"] if d in cal.columns]
    if days:
        active = int(cal[days].max().sum())
        add("Calendar: days of the week with service", f"{active} of 7", active > 0)
        add("Calendar: weekday and weekend differ", "no (same service every day)" if cal[days].nunique().max() <= 1 and len(cal) == 1
            else "yes", len(cal) > 1, warn=True)
    return pd.DataFrame(rows)


def peak_headway(route_hour, peak_hours):
    """Approximate wait between buses in the busy hours: 60 divided by buses per hour."""
    ph = route_hour[route_hour["hour"].isin(peak_hours)]
    return (60 / ph.groupby("route_id")["n_buses"].mean()).rename("peak_headway_min").reset_index()


def explain_route(pipe, X_all, idx):
    """Why did the model predict this class? Replace each feature by its typical value and see how much the probability drops."""
    row = X_all.loc[[idx]]
    p = pipe.predict_proba(row)[0]
    cls = int(p.argmax())
    med = X_all.median()
    out = []
    for f in X_all.columns:
        alt = row.copy()
        alt[f] = med[f]
        out.append({"feature": f, "impact": float(p[cls] - pipe.predict_proba(alt)[0][cls])})
    return ORDER[cls], dict(zip(ORDER, p)), pd.DataFrame(out).sort_values("impact")


def _to_seconds(s):
    p = s.astype(str).str.split(":", expand=True).astype("int32")
    return (p[0] * 3600 + p[1] * 60 + p[2]).astype("int32")


def _haversine(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def _family(s):
    return s.astype(str).str.replace(r"(UP|DOWN)\d*$", "", regex=True)


# ----------------------------------------------------------------------------- features
def build_features(gtfs, city="City"):
    routes, trips, stops, st = (gtfs[k] for k in ["routes", "trips", "stops", "stop_times"])
    stops = stops.copy()
    stops["stop_name"] = stops["stop_name"].fillna("Unknown_" + stops["stop_id"].astype(str))
    stops = stops[stops["stop_lat"].between(8, 37) & stops["stop_lon"].between(68, 98)]
    trips = trips[trips["route_id"].isin(routes["route_id"])]

    pattern = r"^\d{1,3}:\d{2}:\d{2}$"
    ok = (st["stop_id"].isin(stops["stop_id"]) & st["trip_id"].isin(trips["trip_id"])
          & st["arrival_time"].astype(str).str.match(pattern) & st["departure_time"].astype(str).str.match(pattern))
    st = st[ok][["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"]].copy()
    n_stops = st.groupby("trip_id")["stop_id"].transform("size")
    st = st[n_stops >= 2]
    if st.empty:
        raise ValueError("No valid stop times found after cleaning. Check that route_id, trip_id and stop_id use the same "
                         "format in every file, that times look like 08:30:00, and that stop coordinates are inside India.")
    st["dep_sec"] = _to_seconds(st["departure_time"])
    st["arr_sec"] = _to_seconds(st["arrival_time"])
    st["hour"] = ((st["dep_sec"] // 3600) % 24).astype("int8")
    st = st.drop(columns=["arrival_time", "departure_time"]).merge(trips[["trip_id", "route_id"]], on="trip_id")

    # stop usage (demand proxy: busier stop = more passengers)
    stop_events = st.groupby("stop_id").size().rename("n_events")
    stop_routes = st.groupby("stop_id")["route_id"].nunique().rename("n_routes")
    su = (stops[["stop_id", "stop_name", "stop_lat", "stop_lon"]].merge(stop_events, on="stop_id", how="left")
          .merge(stop_routes, on="stop_id", how="left").fillna({"n_events": 0, "n_routes": 0}))
    su["demand_weight"] = su["n_events"] / su["n_events"].max()

    # trip distances
    t = st[["trip_id", "route_id", "stop_id", "stop_sequence"]].merge(stops[["stop_id", "stop_lat", "stop_lon"]], on="stop_id")
    t = t.sort_values(["trip_id", "stop_sequence"]).reset_index(drop=True)
    g = t.groupby("trip_id")
    t["seg_km"] = _haversine(g["stop_lat"].shift(), g["stop_lon"].shift(), t["stop_lat"], t["stop_lon"]).fillna(0)
    trip_feat = g.agg(route_id=("route_id", "first"), n_stops=("stop_id", "count"), distance_km=("seg_km", "sum")).reset_index()
    trip_feat = trip_feat[trip_feat["distance_km"] > 0]
    del t

    # hourly curves and peak hours
    w = su.set_index("stop_id")["demand_weight"]
    tmp = st[["route_id", "trip_id", "stop_id", "hour"]].copy()
    tmp["w"] = tmp["stop_id"].map(w)
    route_hour = tmp.groupby(["route_id", "hour"]).agg(n_buses=("trip_id", "nunique"), stop_events=("trip_id", "size"),
                                                       passenger_index=("w", "sum")).reset_index()
    hourly = route_hour.groupby("hour")[["stop_events", "passenger_index"]].sum().reset_index()
    peak_hours = hourly.loc[hourly["stop_events"] >= hourly["stop_events"].quantile(0.75), "hour"].tolist()
    del tmp

    # route overlap (Jaccard similarity of stop sets)
    rs = st[["route_id", "stop_id"]].drop_duplicates()
    r_cat, s_cat = rs["route_id"].astype("category"), rs["stop_id"].astype("category")
    M = csr_matrix((np.ones(len(rs)), (r_cat.cat.codes, s_cat.cat.codes)))
    inter = (M @ M.T).toarray()
    size = np.asarray(M.sum(1)).ravel()
    jac = inter / (size[:, None] + size[None, :] - inter)
    np.fill_diagonal(jac, 0)
    rids = np.array(r_cat.cat.categories)
    overlap = pd.DataFrame({"route_id": rids, "n_unique_stops": size.astype(int),
                            "max_overlap": jac.max(1), "overlap_partner": rids[jac.argmax(1)]})

    # route table
    agg = st.groupby("route_id").agg(n_events=("trip_id", "size"), n_trips=("trip_id", "nunique"),
                                     first_dep=("dep_sec", "min"), last_dep=("dep_sec", "max")).reset_index()
    agg["span_hr"] = ((agg["last_dep"] - agg["first_dep"]) / 3600).clip(lower=1)
    agg["trips_per_hr"] = agg["n_trips"] / agg["span_hr"]
    agg["headway_min"] = 60 / agg["trips_per_hr"]
    peak = st[st["hour"].isin(peak_hours)].groupby("route_id").size().rename("peak_events")
    agg = agg.merge(peak, on="route_id", how="left").fillna({"peak_events": 0})
    agg["peak_share"] = agg["peak_events"] / agg["n_events"]
    tf = trip_feat.groupby("route_id").agg(route_km=("distance_km", "mean"), mean_stops=("n_stops", "mean")).reset_index()
    tf["stop_spacing_km"] = tf["route_km"] / (tf["mean_stops"] - 1).clip(lower=1)

    rs = rs.merge(su[["stop_id", "n_events", "n_routes", "stop_lat", "stop_lon"]], on="stop_id")
    rs["hub"] = (rs["n_routes"] >= 20).astype(int)
    rs["shared"] = (rs["n_routes"] >= 2).astype(int)
    gr = rs.groupby("route_id")
    geo = pd.DataFrame({"demand_proxy": gr["n_events"].mean(), "centroid_lat": gr["stop_lat"].mean(),
                        "centroid_lon": gr["stop_lon"].mean(), "conn_mean": gr["n_routes"].mean(),
                        "conn_max": gr["n_routes"].max(), "conn_median": gr["n_routes"].median(),
                        "conn_std": gr["n_routes"].std().fillna(0), "hub_share": gr["hub"].mean(),
                        "shared_share": gr["shared"].mean(), "events_p90": gr["n_events"].quantile(0.9),
                        "events_max": gr["n_events"].max()}).reset_index()
    lat0, lon0 = geo["centroid_lat"].median(), geo["centroid_lon"].median()
    geo["dist_center_km"] = _haversine(geo["centroid_lat"], geo["centroid_lon"], lat0, lon0)
    geo["north_km"] = (geo["centroid_lat"] - lat0) * 111.2
    geo["east_km"] = (geo["centroid_lon"] - lon0) * 111.2 * np.cos(np.radians(lat0))

    if "agency_id" not in routes.columns:
        routes = routes.assign(agency_id="AGENCY")
    name_col = "route_long_name" if "route_long_name" in routes.columns else "route_id"
    df = (agg.merge(tf, on="route_id").merge(overlap, on="route_id").merge(geo, on="route_id")
             .merge(routes[["route_id", "agency_id", name_col]].rename(columns={name_col: "route_long_name"}), on="route_id"))
    df["stops_per_km"] = df["n_unique_stops"] / df["route_km"].clip(lower=0.5)
    df["load_ratio"] = df["demand_proxy"] / df["trips_per_hr"]      # demand relative to supply
    df["agency_DTC"] = (df["agency_id"] == "DTC").astype(int)
    df["route_long_name"] = df["route_long_name"].fillna(df["route_id"].astype(str)).astype(str)     # a blank name falls back to the id
    df["route_family"] = _family(df["route_long_name"])
    df.insert(0, "city", city)
    df.insert(1, "route_uid", city + "_" + df["route_id"].astype(str))

    # representative trip per route (for maps) and the middle stop (where to split a long route)
    rep_trips = trips.drop_duplicates("route_id")[["trip_id", "route_id"]]
    rep = (st[st["trip_id"].isin(rep_trips["trip_id"])][["route_id", "stop_id", "stop_sequence"]]
           .merge(stops[["stop_id", "stop_name", "stop_lat", "stop_lon"]], on="stop_id")
           .sort_values(["route_id", "stop_sequence"]))
    rep["pos"] = rep.groupby("route_id").cumcount()
    rep["n"] = rep.groupby("route_id")["stop_id"].transform("size")
    df = df.merge(rep[rep["pos"] == rep["n"] // 2][["route_id", "stop_name"]].rename(columns={"stop_name": "mid_stop"}),
                  on="route_id", how="left")

    names = routes.set_index("route_id")[name_col]
    idx = np.argwhere(np.triu(jac) > 0.8)
    pairs = pd.DataFrame({"route_a": rids[idx[:, 0]], "route_b": rids[idx[:, 1]], "overlap": jac[idx[:, 0], idx[:, 1]]})
    pairs["name_a"], pairs["name_b"] = pairs["route_a"].map(names), pairs["route_b"].map(names)
    pairs.insert(0, "city", city)

    hourly_by_agency = (route_hour.merge(routes[["route_id", "agency_id"]], on="route_id")
                        .groupby(["hour", "agency_id"])["stop_events"].sum().reset_index())
    return dict(route_df=df, hourly=hourly, hourly_by_agency=hourly_by_agency, peak_hours=peak_hours,
                route_hour=route_hour, stops=su, rep_stops=rep[["route_id", "stop_sequence", "stop_name", "stop_lat", "stop_lon"]],
                overlap_pairs=pairs, n_stops=len(stops), n_trips=len(trips))


# ----------------------------------------------------------------------------- models
def _preprocessor(cols):
    log_c = [c for c in cols if c in LOG]
    num_c = [c for c in cols if c not in LOG and c != "agency_DTC"]
    return ColumnTransformer([
        ("log_scale", Pipeline([("log", FunctionTransformer(np.log1p)), ("scale", StandardScaler())]), log_c),
        ("scale", StandardScaler(), num_c),
        ("binary", "passthrough", ["agency_DTC"] if "agency_DTC" in cols else [])])


def _pipe(cols, model):
    return Pipeline([("prep", _preprocessor(cols)), ("model", model)])


def _rf():
    return RandomForestClassifier(300, max_depth=10, min_samples_leaf=3, random_state=RANDOM_STATE, n_jobs=-1)


def run_models(df, conf=0.5):
    """Cluster routes, predict performance for every route (out-of-fold) and evaluate the models."""
    df = df.copy()
    if len(df) < 60:
        raise ValueError("Too few routes to train models (need at least 60).")
    df["performance"] = df.groupby("city")["load_ratio"].transform(lambda s: pd.qcut(s, 3, labels=ORDER)).astype(str)
    y = df["performance"].map({c: i for i, c in enumerate(ORDER)}).to_numpy()
    groups = df["route_family"]

    # --- clustering
    Xc = df[CLUSTER_FEATURES].copy()
    Xc[CLUSTER_LOG] = np.log1p(Xc[CLUSTER_LOG])
    Xs = StandardScaler().fit_transform(Xc)
    ks = []
    for k in range(3, 9):
        lab = KMeans(k, n_init=10, random_state=RANDOM_STATE).fit_predict(Xs)
        ks.append({"k": k, "silhouette": silhouette_score(Xs, lab), "davies_bouldin": davies_bouldin_score(Xs, lab)})
    ks = pd.DataFrame(ks)
    best_k = int(ks.sort_values("silhouette").iloc[-1]["k"])
    km = KMeans(best_k, n_init=10, random_state=RANDOM_STATE).fit(Xs)
    df["cluster"] = km.labels_
    prof = df.groupby("cluster")[["route_km", "trips_per_hr", "load_ratio"]].mean()
    med = df[["route_km", "trips_per_hr"]].median()
    load_level = pd.qcut(prof["load_ratio"].rank(method="first"), 3, labels=["low", "medium", "high"])
    names = {c: f"C{c}: {'Long' if r.route_km > med.route_km else 'Short'}, "
                f"{'frequent' if r.trips_per_hr > med.trips_per_hr else 'infrequent'}, {load_level[c]} load"
             for c, r in prof.iterrows()}
    df["cluster_name"] = df["cluster"].map(names)
    pcs = PCA(2, random_state=RANDOM_STATE).fit_transform(Xs)
    df["pc1"], df["pc2"] = pcs[:, 0], pcs[:, 1]

    kd = np.sort(NearestNeighbors(n_neighbors=8).fit(Xs).kneighbors(Xs)[0][:, -1])
    best = None
    for q in [85, 90, 95]:
        for ms in [5, 8, 10, 15]:
            lab = DBSCAN(eps=float(np.percentile(kd, q)), min_samples=ms).fit_predict(Xs)
            m = lab != -1
            ncl = len(set(lab[m]))
            if ncl >= 2 and (~m).mean() <= 0.10:
                sil = silhouette_score(Xs[m], lab[m])
                if best is None or sil > best[0]:
                    best = (sil, lab, ms, float(np.percentile(kd, q)))
    if best is None:
        best = (np.nan, DBSCAN(eps=float(np.percentile(kd, 90)), min_samples=8).fit_predict(Xs), 8, float(np.percentile(kd, 90)))
    df["is_outlier"] = best[1] == -1

    # --- classification (3 classes): hold-out + cross-validated comparison
    cv = StratifiedGroupKFold(5, shuffle=True, random_state=RANDOM_STATE)
    tr, va = next(cv.split(df[BASE], y, groups))
    pipe = _pipe(BASE, _rf()).fit(df.iloc[tr][BASE], y[tr])
    pv = pipe.predict(df.iloc[va][BASE])
    proba_va = pipe.predict_proba(df.iloc[va][BASE])
    cm = pd.DataFrame(confusion_matrix(y[va], pv, labels=[0, 1, 2]), index=ORDER, columns=ORDER)
    imp = pd.Series(pipe.named_steps["model"].feature_importances_,
                    index=[c for c in LOG if c in BASE] + [c for c in BASE if c not in LOG and c != "agency_DTC"] + ["agency_DTC"]
                    ).sort_values()

    cands = {"Baseline (random guess)": DummyClassifier(strategy="stratified", random_state=RANDOM_STATE),
             "Logistic Regression": LogisticRegression(max_iter=2000), "Random Forest": _rf()}
    if XGBClassifier is not None:
        cands["XGBoost"] = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.9,
                                         colsample_bytree=0.9, random_state=RANDOM_STATE, eval_metric="mlogloss")
    rows = []
    for name, mdl in cands.items():
        r = cross_validate(_pipe(BASE, mdl), df.iloc[tr][BASE], y[tr], groups=groups.iloc[tr], cv=cv,
                           scoring={"accuracy": "accuracy", "f1": "f1_macro"}, n_jobs=-1)
        rows.append({"model": name, "cv_accuracy": r["test_accuracy"].mean(), "cv_f1_macro": r["test_f1"].mean()})
    comparison = pd.DataFrame(rows)

    # out-of-fold probabilities for every route (nobody is scored by a model that saw it)
    oof = cross_val_predict(_pipe(BASE, _rf()), df[BASE], y, groups=groups, cv=cv, method="predict_proba", n_jobs=-1)
    for i, c in enumerate(ORDER):
        df[f"p_{c}"] = oof[:, i]
    df["predicted_class"] = [ORDER[i] for i in oof.argmax(1)]
    df["confidence"] = oof.max(1)
    df["problem_type"] = np.select([df["p_overcrowded"] >= conf, df["p_underutilized"] >= conf],
                                   ["overcrowded", "underutilized"], default="balanced / uncertain")
    df["inefficiency_score"] = df[["p_overcrowded", "p_underutilized"]].max(axis=1)

    # --- two-class model: overcrowded vs underutilized (clear cases only)
    feats2 = BASE + NET
    clear = np.where(y != 1)[0]
    y2 = (y[clear] == 2).astype(int)
    cv2 = StratifiedGroupKFold(5, shuffle=True, random_state=RANDOM_STATE)
    tr2, va2 = next(cv2.split(df.iloc[clear][feats2], y2, groups.iloc[clear]))
    p2 = _pipe(feats2, _rf()).fit(df.iloc[clear[tr2]][feats2], y2[tr2])
    pred2 = p2.predict(df.iloc[clear[va2]][feats2])

    metrics = dict(
        n_routes=len(df), best_k=best_k, ks=ks, kmeans_silhouette=float(ks.loc[ks.k == best_k, "silhouette"].iloc[0]),
        dbscan_silhouette=float(best[0]), dbscan_outliers=int(df["is_outlier"].sum()), dbscan_min_samples=best[2], dbscan_eps=best[3],
        acc3=accuracy_score(y[va], pv), balanced_acc3=balanced_accuracy_score(y[va], pv),
        f1_3=f1_score(y[va], pv, average="macro"), auc3=roc_auc_score(y[va], proba_va, multi_class="ovr"),
        oof_acc3=float((df["predicted_class"] == df["performance"]).mean()), confusion=cm, importance=imp,
        comparison=comparison, acc2=accuracy_score(y2[va2], pred2), f1_2=f1_score(y2[va2], pred2, average="macro"),
        clear_share=len(clear) / len(df), n_val=len(va), model3=pipe)
    return df, metrics


# ----------------------------------------------------------------------------- optimisation
def optimize(df, pairs, max_up=2.0, max_down=0.5, merge_overlap=0.8, long_quantile=0.75):
    """Turn predictions into merge / split / frequency suggestions and simulate the optimised network."""
    r = df.drop(columns=[c for c in ["partner_id", "partner_name", "merge_overlap", "partner_tph", "partner_class",
                                     "partner_retired", "absorbed_tph", "action", "new_trips_per_hr"] if c in df], errors="ignore").copy()

    p = pairs[pairs["overlap"] >= merge_overlap]
    p = p[_family(p["name_a"]) != _family(p["name_b"])]            # UP and DOWN of one route are not merge partners
    cols = ["city", "route_id", "partner_id", "partner_name", "merge_overlap"]
    fwd = p.rename(columns={"route_a": "route_id", "route_b": "partner_id", "name_b": "partner_name", "overlap": "merge_overlap"})[cols]
    bwd = p.rename(columns={"route_b": "route_id", "route_a": "partner_id", "name_a": "partner_name", "overlap": "merge_overlap"})[cols]
    best = pd.concat([fwd, bwd]).sort_values("merge_overlap", ascending=False).drop_duplicates(["city", "route_id"])
    r = r.merge(best, on=["city", "route_id"], how="left")
    r["partner_id"] = r["partner_id"].astype("Int64")
    ps = r[["city", "route_id", "trips_per_hr", "problem_type"]].rename(
        columns={"route_id": "partner_id", "trips_per_hr": "partner_tph", "problem_type": "partner_class"})
    ps["partner_id"] = ps["partner_id"].astype("Int64")
    r = r.merge(ps, on=["city", "partner_id"], how="left")

    weaker = (r["trips_per_hr"] < r["partner_tph"]) | ((r["trips_per_hr"] == r["partner_tph"]) & (r["route_id"] > r["partner_id"]))
    merge_ok = ((r["problem_type"] == "underutilized") & r["partner_id"].notna() & (r["partner_class"] != "overcrowded") & weaker)
    flag = r[["city", "route_id"]].assign(m=merge_ok.values).rename(columns={"route_id": "partner_id", "m": "partner_retired"})
    flag["partner_id"] = flag["partner_id"].astype("Int64")
    r = r.merge(flag, on=["city", "partner_id"], how="left")
    r["partner_retired"] = r["partner_retired"].fillna(False).astype(bool)
    merge_ok = merge_ok.to_numpy() & ~r["partner_retired"].to_numpy()

    long_cut = r.groupby("city")["route_km"].transform(lambda s: s.quantile(long_quantile))
    split_ok = ((r["problem_type"] == "overcrowded") & (r["route_km"] >= long_cut)).to_numpy() & ~merge_ok
    r["action"] = np.select([merge_ok, split_ok, r["problem_type"] == "overcrowded", r["problem_type"] == "underutilized"],
                            ["Merge", "Split", "Increase frequency", "Reduce frequency"], default="Keep as is")

    absorb = (r[r["action"] == "Merge"].groupby(["city", "partner_id"])["trips_per_hr"].sum() * 0.5).rename("absorbed_tph").reset_index()
    absorb = absorb.rename(columns={"partner_id": "route_id"})
    absorb["route_id"] = absorb["route_id"].astype(r["route_id"].dtype)
    r = r.merge(absorb, on=["city", "route_id"], how="left")
    r["absorbed_tph"] = r["absorbed_tph"].fillna(0)
    r.loc[(r["absorbed_tph"] > 0) & (r["action"] != "Merge"), "action"] = "Absorb merged route"

    need = r["demand_proxy"] / r.groupby("city")["load_ratio"].transform("median")
    r["new_trips_per_hr"] = r["trips_per_hr"]
    m = r["action"] == "Increase frequency"
    r.loc[m, "new_trips_per_hr"] = np.maximum(r.loc[m, "trips_per_hr"], np.minimum(need[m], r.loc[m, "trips_per_hr"] * max_up))
    m = r["action"] == "Reduce frequency"
    r.loc[m, "new_trips_per_hr"] = np.minimum(r.loc[m, "trips_per_hr"], np.maximum(need[m], r.loc[m, "trips_per_hr"] * max_down))
    m = r["action"] == "Split";              r.loc[m, "new_trips_per_hr"] = r.loc[m, "trips_per_hr"] * 2
    m = r["action"] == "Absorb merged route"; r.loc[m, "new_trips_per_hr"] = r.loc[m, "trips_per_hr"] + r.loc[m, "absorbed_tph"]
    retired = (r["action"] == "Merge").to_numpy()
    r.loc[retired, "new_trips_per_hr"] = np.nan

    r["new_load_ratio"] = r["demand_proxy"] / r["new_trips_per_hr"]
    r.loc[r["action"] == "Split", "new_load_ratio"] = r["load_ratio"] / 2
    r["trips_day_before"] = r["n_trips"]
    r["trips_day_after"] = r["n_trips"] * (r["new_trips_per_hr"] / r["trips_per_hr"])
    r.loc[r["action"] == "Split", "trips_day_after"] = r["n_trips"]
    r.loc[retired, "trips_day_after"] = 0

    def describe(x):
        if x["action"] == "Merge":
            return f"Merge into {x['partner_name']} ({x['merge_overlap']:.0%} shared stops)"
        if x["action"] == "Split":
            return f"Split into two routes at {x['mid_stop']}"
        if x["action"] == "Absorb merged route":
            return f"Keep and absorb a merged route; raise to {x['new_trips_per_hr']:.1f} trips/hr"
        if x["action"] in ("Increase frequency", "Reduce frequency"):
            return f"{x['action']}: {x['trips_per_hr']:.1f} to {x['new_trips_per_hr']:.1f} trips/hr"
        return "No change"
    r["suggestion"] = r.apply(describe, axis=1)

    hi = r.groupby("city")["load_ratio"].transform(lambda s: s.quantile(2 / 3))
    lo = r.groupby("city")["load_ratio"].transform(lambda s: s.quantile(1 / 3))
    act = ~retired
    cv = lambda s: s.std() / s.mean()
    flagged = r["action"].isin(["Increase frequency", "Split"])
    over = r["problem_type"] == "overcrowded"
    impact = pd.DataFrame({
        "metric": ["Routes in service", "Overcrowded routes (top third of load)", "Underutilized routes (bottom third of load)",
                   "Load imbalance (coefficient of variation)", "Avg wait on overcrowded routes (min)", "Bus trips per day"],
        "before": [len(r), int((r["load_ratio"] > hi).sum()), int((r["load_ratio"] < lo).sum()), cv(r["load_ratio"]),
                   (60 / r.loc[over, "trips_per_hr"]).mean(), r["trips_day_before"].sum()],
        "after": [int(act.sum()), int((r.loc[act, "new_load_ratio"] > hi[act]).sum()), int((r.loc[act, "new_load_ratio"] < lo[act]).sum()),
                  cv(r.loc[act, "new_load_ratio"]), (60 / r.loc[over, "new_trips_per_hr"].fillna(r["trips_per_hr"])).mean(),
                  r["trips_day_after"].sum()]})
    impact["change_%"] = (impact["after"] / impact["before"] - 1) * 100
    delta = r["trips_day_after"] - r["trips_day_before"]
    summary = dict(added=float(delta.clip(lower=0).sum()), removed=float((-delta).clip(lower=0).sum()),
                   counts=r["action"].value_counts().to_dict())
    return r, impact, summary


def run_analysis(folder, city="City", conf=0.5):
    gtfs = load_gtfs(folder)
    audit = audit_gtfs(gtfs)
    parts = build_features(gtfs, city)
    df, metrics = run_models(parts["route_df"], conf)
    parts["route_df"] = df
    parts["metrics"] = metrics
    parts["audit"] = audit
    return parts
