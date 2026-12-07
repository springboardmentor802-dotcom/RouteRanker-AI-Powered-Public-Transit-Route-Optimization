from __future__ import annotations
import io
import zipfile
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, triu
from sklearn.cluster import DBSCAN, KMeans
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import (ExtraTreesRegressor,RandomForestClassifier,RandomForestRegressor)
from sklearn.impute import SimpleImputer
from sklearn.metrics import ( accuracy_score,confusion_matrix,f1_score,mean_absolute_error,mean_squared_error,precision_score,r2_score,recall_score,silhouette_score)
from sklearn.model_selection import KFold, StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
try:
    from xgboost import XGBClassifier, XGBRegressor
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False
try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False
NUMERIC_FEATURES = ["route_length_km","unique_stops","avg_stops_per_trip","service_span_hours"]
CATEGORICAL_FEATURES = ["source_dataset", "route_type"]
MODEL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES + ["route_length_missing"]
TARGET_COL = "trip_count"
ACTIVITY_CLASSES = ["Low", "Medium", "High"]
def make_preprocessor() -> ColumnTransformer:
    """Leakage-safe ColumnTransformer for mixed numeric + categorical route features."""
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipe, NUMERIC_FEATURES),
        ("categorical", categorical_pipe, CATEGORICAL_FEATURES),
        ("missing_length", "passthrough", ["route_length_missing"]),
    ])
def _normalize_zip_member(name: str) -> str:
    return Path(name).name.strip()
def _gtfs_time_to_sec(series: pd.Series) -> pd.Series:
    parts = series.astype(str).str.strip().str.split(":", expand=True)
    if parts.shape[1] < 3:
        return pd.Series(np.nan, index=series.index)
    h = pd.to_numeric(parts[0], errors="coerce")
    m = pd.to_numeric(parts[1], errors="coerce")
    s = pd.to_numeric(parts[2], errors="coerce")
    return h * 3600 + m * 60 + s
def _build_from_raw_gtfs(zf: zipfile.ZipFile, source_name: str = "uploaded_gtfs") -> dict[str, pd.DataFrame]:
    """Fallback converter when a user uploads a raw GTFS zip instead of my data.zip."""
    names = {_normalize_zip_member(n).lower(): n for n in zf.namelist() if not n.endswith("/")}
    required_gtfs = {"routes.txt", "trips.txt", "stops.txt", "stop_times.txt"}
    if not required_gtfs.issubset(names.keys()):
        missing = sorted(required_gtfs - set(names.keys()))
        raise ValueError(f"GTFS zip is missing required files: {', '.join(missing)}")
    routes = pd.read_csv(zf.open(names["routes.txt"]), dtype=str, low_memory=False)
    trips = pd.read_csv(zf.open(names["trips.txt"]), dtype=str, low_memory=False)
    stops = pd.read_csv(zf.open(names["stops.txt"]), dtype=str, low_memory=False)
    stop_times = pd.read_csv(zf.open(names["stop_times.txt"]), dtype=str, low_memory=False)
    for df_tmp in (routes, trips, stops, stop_times):
        df_tmp["source_dataset"] = source_name
    stops["stop_lat"] = pd.to_numeric(stops.get("stop_lat"), errors="coerce")
    stops["stop_lon"] = pd.to_numeric(stops.get("stop_lon"), errors="coerce")
    stop_times["stop_sequence_num"] = pd.to_numeric(stop_times.get("stop_sequence"), errors="coerce")
    trip_route = trips[["trip_id", "route_id"]].drop_duplicates()
    st_merged = stop_times.merge(trip_route, on="trip_id", how="inner")
    trip_counts = trips.groupby("route_id")["trip_id"].nunique().rename("trip_count")
    stops_per_trip = st_merged.groupby(["route_id", "trip_id"])["stop_id"].nunique().groupby("route_id").mean().rename("avg_stops_per_trip")
    unique_stops = st_merged.groupby("route_id")["stop_id"].nunique().rename("unique_stops")
    dep_sec = _gtfs_time_to_sec(st_merged.get("departure_time", st_merged.get("arrival_time", pd.Series(dtype=str))))
    arr_sec = _gtfs_time_to_sec(st_merged.get("arrival_time", st_merged.get("departure_time", pd.Series(dtype=str))))
    st_merged["_dep"] = dep_sec
    st_merged["_arr"] = arr_sec
    span = st_merged.groupby("route_id").agg(first_dep=("_dep", "min"), last_arr=("_arr", "max"))
    span["service_span_hours"] = ((span["last_arr"] - span["first_dep"]) / 3600.0).clip(lower=0)
    master = routes.copy()
    master["master_route_key"] = source_name + "|" + master["route_id"].astype(str)
    if "route_type" not in master.columns:
        master["route_type"] = "3"
    master = master.merge(trip_counts, on="route_id", how="left")
    master = master.merge(stops_per_trip, on="route_id", how="left")
    master = master.merge(unique_stops, on="route_id", how="left")
    master = master.merge(span[["service_span_hours"]], on="route_id", how="left")
    master["trip_count"] = master["trip_count"].fillna(0)
    bridge = (st_merged.groupby(["route_id", "stop_id"], as_index=False).agg(stop_time_rows=("trip_id", "count"),n_trips=("trip_id", "nunique"),min_stop_sequence=("stop_sequence_num", "min"),max_stop_sequence=("stop_sequence_num", "max")))
    bridge["source_dataset"] = source_name
    bridge["master_route_key"] = source_name + "|" + bridge["route_id"].astype(str)
    stop_coords = stops[["stop_id", "stop_lat", "stop_lon"]].dropna()
    b_coords = bridge.merge(stop_coords, on="stop_id", how="left")
    r_bounds = b_coords.groupby("route_id").agg(lat_min=("stop_lat", "min"), lat_max=("stop_lat", "max"),
        lon_min=("stop_lon", "min"), lon_max=("stop_lon", "max"),
    )
    r_bounds["route_length_km"] = np.sqrt(
        ((r_bounds["lat_max"] - r_bounds["lat_min"]) * 111.0) ** 2
        + ((r_bounds["lon_max"] - r_bounds["lon_min"]) * 111.0 * np.cos(np.radians(r_bounds["lat_min"].fillna(20)))) ** 2
    )
    master = master.merge(r_bounds[["route_length_km"]], on="route_id", how="left")
    shapes = pd.DataFrame()
    if "shapes.txt" in names:
        shapes = pd.read_csv(zf.open(names["shapes.txt"]), low_memory=False)
        shapes["source_dataset"] = source_name
    return {
        "master": master,
        "bridge": bridge,
        "stops": stops,
        "shapes": shapes,
        "data_mode": "Raw GTFS Feed (auto-aggregated)",
    }
def load_uploaded_package(uploaded_bytes: bytes, filename: str = "my data.zip") -> dict[str, Any]:
    """load a user-uploaded ZIP or CSV file and return the master dataset + supporting files."""
    if filename.lower().endswith(".csv"):
        master = pd.read_csv(io.BytesIO(uploaded_bytes), low_memory=False)
        return {
            "master": master,
            "bridge": pd.DataFrame(),
            "stops": pd.DataFrame(),
            "shapes": pd.DataFrame(),
            "hourly": pd.DataFrame(),
            "data_mode": "Single Master CSV",
            "file_inventory": {filename: len(master)},
        }
    with zipfile.ZipFile(io.BytesIO(uploaded_bytes)) as zf:
        members = {_normalize_zip_member(n): n for n in zf.namelist() if not n.endswith("/")}
        lower_map = {k.lower(): v for k, v in members.items()}
        if "routeranker_master_dataset.csv" in lower_map:
            master = pd.read_csv(zf.open(lower_map["routeranker_master_dataset.csv"]), low_memory=False)
            bridge = (
                pd.read_csv(zf.open(lower_map["support_route_stop_bridge.csv"]), low_memory=False)
                if "support_route_stop_bridge.csv" in lower_map
                else pd.DataFrame()
            )
            stops = (
                pd.read_csv(zf.open(lower_map["support_stops.csv"]), low_memory=False)
                if "support_stops.csv" in lower_map
                else pd.DataFrame()
            )
            shapes = (
                pd.read_csv(zf.open(lower_map["support_shapes.csv"]), low_memory=False)
                if "support_shapes.csv" in lower_map
                else pd.DataFrame()
            )
            hourly = (
                pd.read_csv(zf.open(lower_map["support_hourly_activity.csv"]), low_memory=False)
                if "support_hourly_activity.csv" in lower_map
                else pd.DataFrame()
            )
            inventory = {
                "ROUTERANKER_MASTER_DATASET.csv": len(master),
                "SUPPORT_route_stop_bridge.csv": len(bridge),
                "SUPPORT_stops.csv": len(stops),
                "SUPPORT_shapes.csv": len(shapes),
                "SUPPORT_hourly_activity.csv": len(hourly),
            }
            return {
                "master": master,
                "bridge": bridge,
                "stops": stops,
                "shapes": shapes,
                "hourly": hourly,
                "data_mode": "Week 4 Preprocessed Package (my data)",
                "file_inventory": inventory,
            }
        if "routes.txt" in lower_map and "trips.txt" in lower_map:
            stem = Path(filename).stem.replace(" ", "_").lower() or "gtfs_feed"
            out = _build_from_raw_gtfs(zf, source_name=stem)
            out["hourly"] = pd.DataFrame()
            out["file_inventory"] = {
                "master_routes": len(out["master"]),
                "route_stop_bridge": len(out["bridge"]),
                "stops": len(out["stops"]),
            }
            return out
        raise ValueError(
            "Uploaded ZIP must contain either `ROUTERANKER_MASTER_DATASET.csv` (from Week 4 `my data`) "
            "or raw GTFS files (`routes.txt`, `trips.txt`, `stops.txt`, `stop_times.txt`)."
        )
def prepare_model_dataframe(master_df: pd.DataFrame) -> pd.DataFrame:
    """Clean and standardize the master dataset for Milestone 3 training & inference."""
    required = {"route_id", "source_dataset", TARGET_COL, "unique_stops", "avg_stops_per_trip", "service_span_hours"}
    missing = required - set(master_df.columns)
    if missing:
        raise ValueError(f"Master dataset missing required columns: {sorted(missing)}")
    df = master_df.copy()
    if "route_type" not in df.columns:
        df["route_type"] = "3"
    if "route_length_km" not in df.columns:
        df["route_length_km"] = np.nan
    if "master_route_key" not in df.columns:
        df["master_route_key"] = df["source_dataset"].astype(str) + "|" + df["route_id"].astype(str)
    for col in NUMERIC_FEATURES + [TARGET_COL]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["route_length_missing"] = df["route_length_km"].isna().astype(int)
    df["source_dataset"] = df["source_dataset"].fillna("unknown").astype(str).str.strip()
    df["route_type"] = df["route_type"].fillna("3").astype(str).str.strip()
    df = df.dropna(subset=[TARGET_COL]).copy()
    df = df[df[TARGET_COL] >= 0].copy()
    df["Route_Activity"] = np.select(
        [df[TARGET_COL] <= 5, df[TARGET_COL].between(6, 50), df[TARGET_COL] > 50],
        ACTIVITY_CLASSES,
        default="Low",
    )
    return df.reset_index(drop=True)
def train_milestone3_models(
    df: pd.DataFrame,
    test_size: float = 0.20,
    cv_folds: int = 5,
    run_cv: bool = True,
) -> dict[str, Any]:
    """Train Week 5 Regression & Classification models using leakage-safe pipelines."""
    data = prepare_model_dataframe(df)
    X = data[MODEL_FEATURES]
    y_reg = data[TARGET_COL].astype(float)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_reg, test_size=test_size, random_state=42
    )
    regressors: dict[str, Any] = {
        "Random Forest": Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", RandomForestRegressor(n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=-1)),
        ]),
        "Tuned Random Forest": Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", RandomForestRegressor(
                n_estimators=260, max_depth=12, min_samples_split=8, min_samples_leaf=1, random_state=42, n_jobs=-1
            )),
        ]),
        "Extra Trees": Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", ExtraTreesRegressor(n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=-1)),
        ]),
        "Log1p Random Forest": TransformedTargetRegressor(
            regressor=Pipeline([
                ("preprocessor", make_preprocessor()),
                ("model", RandomForestRegressor(n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=-1)),
            ]),
            func=np.log1p,
            inverse_func=np.expm1,
        ),
    }
    if HAS_XGBOOST:
        regressors["XGBoost"] = Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", XGBRegressor(
                n_estimators=240, max_depth=6, learning_rate=0.05,
                subsample=0.8, colsample_bytree=0.8, objective="reg:squarederror",
                random_state=42, n_jobs=-1,
            )),
        ])

    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=42)
    reg_rows = []
    fitted_reg = {}
    for name, pipe in regressors.items():
        if run_cv:
            cv_scores = cross_validate(
                pipe, X_train, y_train, cv=kf,
                scoring={"mae": "neg_mean_absolute_error", "rmse": "neg_root_mean_squared_error", "r2": "r2"},
                n_jobs=1,
            )
            cv_mae = float(-cv_scores["test_mae"].mean())
            cv_mae_std = float(cv_scores["test_mae"].std())
            cv_rmse = float(-cv_scores["test_rmse"].mean())
            cv_r2 = float(cv_scores["test_r2"].mean())
        else:
            cv_mae = cv_mae_std = cv_rmse = cv_r2 = np.nan

        pipe.fit(X_train, y_train)
        pred = np.maximum(0.0, pipe.predict(X_test))
        hold_mae = float(mean_absolute_error(y_test, pred))
        hold_rmse = float(np.sqrt(mean_squared_error(y_test, pred)))
        hold_r2 = float(r2_score(y_test, pred))
        reg_rows.append({
            "Model": name,
            "Holdout_MAE": round(hold_mae, 3),
            "Holdout_RMSE": round(hold_rmse, 3),
            "Holdout_R2": round(hold_r2, 4),
            # Keep CV fields missing when CV is disabled; holdout metrics have
            # their own columns and must never be mislabeled as cross-validation.
            "CV_MAE_Mean": round(cv_mae, 3) if run_cv else np.nan,
            "CV_MAE_Std": round(cv_mae_std, 3) if run_cv else np.nan,
            "CV_RMSE_Mean": round(cv_rmse, 3) if run_cv else np.nan,
            "CV_R2_Mean": round(cv_r2, 4) if run_cv else np.nan,
        })
        fitted_reg[name] = pipe

    reg_metrics_df = pd.DataFrame(reg_rows)
    sort_cols = ["CV_RMSE_Mean", "CV_MAE_Mean"] if run_cv else ["Holdout_RMSE", "Holdout_MAE"]
    reg_metrics_df = reg_metrics_df.sort_values(sort_cols).reset_index(drop=True)
    selected_reg_name = str(reg_metrics_df.iloc[0]["Model"])
    selected_reg_model = fitted_reg[selected_reg_name]
    #Classification: Random Forest & XGBoost 
    le = LabelEncoder()
    le.fit(ACTIVITY_CLASSES)
    y_cls_enc = le.transform(data["Route_Activity"])
    Xc_train, Xc_test, yc_train, yc_test = train_test_split(
        X, y_cls_enc, test_size=test_size, random_state=42, stratify=y_cls_enc
    )
    classifiers: dict[str, Any] = {
        "Random Forest Classifier": Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", RandomForestClassifier(n_estimators=220, class_weight="balanced", random_state=42, n_jobs=-1)),
        ])
    }
    if HAS_XGBOOST:
        classifiers["XGBoost Classifier"] = Pipeline([
            ("preprocessor", make_preprocessor()),
            ("model", XGBClassifier(
                n_estimators=200, max_depth=6, learning_rate=0.05,
                objective="multi:softprob", eval_metric="mlogloss",
                num_class=len(ACTIVITY_CLASSES), random_state=42, n_jobs=-1,
            )),
        ])
    skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
    cls_rows = []
    fitted_cls = {}
    confusion_matrices = {}
    for name, pipe in classifiers.items():
        if run_cv:
            sc = cross_validate(pipe, Xc_train, yc_train, cv=skf, scoring=["accuracy", "f1_weighted"], n_jobs=1)
            cv_acc = float(sc["test_accuracy"].mean())
            cv_f1 = float(sc["test_f1_weighted"].mean())
        else:
            cv_acc = cv_f1 = np.nan
        pipe.fit(Xc_train, yc_train)
        pred_cls = pipe.predict(Xc_test)
        acc = float(accuracy_score(yc_test, pred_cls))
        prec = float(precision_score(yc_test, pred_cls, average="weighted", zero_division=0))
        rec = float(recall_score(yc_test, pred_cls, average="weighted", zero_division=0))
        f1 = float(f1_score(yc_test, pred_cls, average="weighted", zero_division=0))
        cls_rows.append({
            "Model": name,
            "Holdout_Accuracy": round(acc, 4),
            "Precision_Weighted": round(prec, 4),
            "Recall_Weighted": round(rec, 4),
            "Holdout_F1": round(f1, 4),
            "CV_Accuracy": round(cv_acc, 4) if run_cv else np.nan,
            "CV_F1_Weighted": round(cv_f1, 4) if run_cv else np.nan,
        })
        fitted_cls[name] = pipe
        confusion_matrices[name] = confusion_matrix(yc_test, pred_cls, labels=range(len(le.classes_)))
    cls_metrics_df = pd.DataFrame(cls_rows).sort_values("Holdout_F1", ascending=False).reset_index(drop=True)
    selected_cls_name = str(cls_metrics_df.iloc[0]["Model"])
    selected_cls_model = fitted_cls[selected_cls_name]
    return {
        "data": data,
        "X_test_index": X_test.index,
        "reg_models": fitted_reg,
        "reg_metrics": reg_metrics_df,
        "selected_reg_name": selected_reg_name,
        "selected_reg_model": selected_reg_model,
        "cls_models": fitted_cls,
        "cls_metrics": cls_metrics_df,
        "selected_cls_name": selected_cls_name,
        "selected_cls_model": selected_cls_model,
        "label_encoder": le,
        "confusion_matrices": confusion_matrices,
    }
def run_week6_inference(
    trained: dict[str, Any],
    scope: str = "Unseen Holdout Set (20%)",
    threshold_pct: float = 0.25,
    max_cap_pct: float = 0.10,
) -> pd.DataFrame:
    """Run Week 6 inference on unseen holdout routes or full dataset."""
    if not 0.0 <= threshold_pct <= 1.0:
        raise ValueError("threshold_pct must be between 0 and 1.")
    if not 0.0 <= max_cap_pct <= 1.0:
        raise ValueError("max_cap_pct must be between 0 and 1.")
    data = trained["data"]
    if scope.startswith("Unseen"):
        inf = data.loc[trained["X_test_index"]].copy()
    else:
        inf = data.copy()
    X_inf = inf[MODEL_FEATURES]
    reg_model = trained["selected_reg_model"]
    cls_model = trained["selected_cls_model"]
    le = trained["label_encoder"]
    preds = np.maximum(0.0, reg_model.predict(X_inf))
    cls_preds = le.inverse_transform(cls_model.predict(X_inf))
    inf["Actual_Trips"] = inf[TARGET_COL].astype(float)
    inf["Predicted_Trips"] = np.round(preds, 2)
    inf["Predicted_Activity_Band"] = cls_preds
    inf["Trip_Difference"] = (inf["Actual_Trips"] - inf["Predicted_Trips"]).round(2)
    inf["Absolute_Difference"] = inf["Trip_Difference"].abs().round(2)
    inf["Route_Status"] = np.select(
        [
            inf["Actual_Trips"] > inf["Predicted_Trips"] * (1.0 + threshold_pct),
            inf["Actual_Trips"] < inf["Predicted_Trips"] * (1.0 - threshold_pct),
        ],
        [
            "Overutilized (Higher than expected)",
            "Underutilized (Lower than expected)",
        ],
        default="Balanced",
    )
    # Frequency review & 10% capped scenario
    denom = inf["Actual_Trips"].replace(0, np.nan)
    inf["Relative_Baseline_Gap"] = ((inf["Predicted_Trips"] - inf["Actual_Trips"]) / denom).fillna(0.0)
    inf["Action"] = np.select(
        [
            inf["Route_Status"] == "Underutilized (Lower than expected)",
            inf["Route_Status"] == "Overutilized (Higher than expected)",
        ],
        [
            "Review frequency increase (Service gap)",
            "Review frequency reduction (Excess supply)",
        ],
        default="Maintain current frequency",
    )
    inf["Review_Priority"] = np.select(
        [
            inf["Relative_Baseline_Gap"].abs() >= 0.50,
            inf["Relative_Baseline_Gap"].abs() >= threshold_pct,
        ],
        ["High", "Medium"],
        default="Low",
    )
    # Trips are discrete counts. Floor the permitted movement so rounding
    # cannot exceed the configured percentage cap (small routes may allow 0).
    max_step = np.floor(inf["Actual_Trips"].clip(lower=0) * max_cap_pct)
    movement = (inf["Predicted_Trips"] - inf["Actual_Trips"]).clip(lower=-max_step, upper=max_step)
    movement = movement.where(inf["Route_Status"] != "Balanced", 0.0)
    inf["Scenario_Trips_Capped"] = np.maximum(0.0, np.rint(inf["Actual_Trips"] + movement))
    inf["Scenario_Trip_Change"] = inf["Scenario_Trips_Capped"] - inf["Actual_Trips"]
    inf["Baseline_Target_Trips"] = np.maximum(0.0, np.rint(inf["Predicted_Trips"]))
    return inf.reset_index(drop=True)
def build_split_candidates(inf: pd.DataFrame) -> pd.DataFrame:
    """Identify top-decile long & high-stop routes for split review."""
    valid = inf.dropna(subset=["route_length_km", "unique_stops"]).copy()
    if valid.empty:
        return pd.DataFrame()
    len_cut = float(valid["route_length_km"].quantile(0.90))
    stop_cut = float(valid["unique_stops"].quantile(0.90))
    cand = valid[(valid["route_length_km"] >= len_cut) & (valid["unique_stops"] >= stop_cut)].copy()
    cand["Length_90th_Pct_KM"] = round(len_cut, 2)
    cand["Stops_90th_Pct"] = round(stop_cut, 1)
    cand["Action"] = "Review long route for possible split"
    return cand.sort_values(["route_length_km", "unique_stops"], ascending=False).reset_index(drop=True)
def build_merge_candidates(
    bridge: pd.DataFrame,
    master: pd.DataFrame,
    min_jaccard: float = 0.50,
    min_shared_stops: int = 3,
    min_coverage: float = 75.0,
) -> pd.DataFrame:
    """Sparse-matrix stop-overlap merge candidates (Notebook 4 + optimization_engine)."""
    if not bridge.empty and {"source_dataset", "master_route_key", "route_id", "stop_id"}.issubset(bridge.columns):
        b = bridge[["source_dataset", "master_route_key", "route_id", "stop_id"]].dropna().drop_duplicates().copy()
        b["master_route_key"] = b["master_route_key"].astype(str)
        b["stop_id"] = b["stop_id"].astype(str)
        meta_cols = [c for c in ["source_dataset", "master_route_key", "route_id", "route_type", "route_short_name", "route_long_name", "trip_count"] if c in master.columns]
        meta = master[meta_cols].drop_duplicates(["source_dataset", "master_route_key"]).copy()
        meta["master_route_key"] = meta["master_route_key"].astype(str)
        rows = []
        for city, grp in b.groupby("source_dataset", sort=False):
            r_keys = grp["master_route_key"].drop_duplicates().tolist()
            s_ids = grp["stop_id"].drop_duplicates().tolist()
            if len(r_keys) < 2 or not s_ids:
                continue
            r_idx = {v: i for i, v in enumerate(r_keys)}
            s_idx = {v: i for i, v in enumerate(s_ids)}
            rr = grp["master_route_key"].map(r_idx).to_numpy()
            cc = grp["stop_id"].map(s_idx).to_numpy()
            mat = csr_matrix((np.ones(len(rr), dtype=np.int32), (rr, cc)), shape=(len(r_keys), len(s_ids)))
            mat.data[:] = 1
            inter = triu(mat @ mat.T, k=1).tocoo()
            sizes = np.asarray(mat.sum(axis=1)).ravel()
            for i, j, shared in zip(inter.row, inter.col, inter.data):
                if shared < min_shared_stops:
                    continue
                sa, sb = int(sizes[i]), int(sizes[j])
                union = sa + sb - int(shared)
                jacc = float(shared / union) if union else 0.0
                cov = float(shared / min(sa, sb) * 100.0) if min(sa, sb) else 0.0
                if jacc < min_jaccard or cov < min_coverage:
                    continue
                rows.append({
                    "City": city,
                    "Route_A_Key": r_keys[i],
                    "Route_B_Key": r_keys[j],
                    "Shared_Stops": int(shared),
                    "Route_1_Stops": sa,
                    "Route_2_Stops": sb,
                    "Jaccard_Similarity": round(jacc, 4),
                    "Smaller_Route_Coverage_Pct": round(cov, 2),
                })
        pairs = pd.DataFrame(rows)
        if pairs.empty:
            return pairs
        left = meta.add_prefix("A_")
        right = meta.add_prefix("B_")
        pairs = pairs.merge(left, left_on="Route_A_Key", right_on="A_master_route_key", how="left")
        pairs = pairs.merge(right, left_on="Route_B_Key", right_on="B_master_route_key", how="left")
        if "A_route_type" in pairs and "B_route_type" in pairs:
            pairs = pairs[
                pairs["A_route_type"].isna()
                | pairs["B_route_type"].isna()
                | (pairs["A_route_type"].astype(str) == pairs["B_route_type"].astype(str))
            ]
        pairs["Route_1"] = pairs.get("A_route_id", pairs["Route_A_Key"]).astype(str)
        pairs["Route_2"] = pairs.get("B_route_id", pairs["Route_B_Key"]).astype(str)
        pairs["Action"] = "Review potential route merge"
        keep = [
            "City", "Route_1", "Route_2", "Shared_Stops", "Route_1_Stops", "Route_2_Stops",
            "Jaccard_Similarity", "Smaller_Route_Coverage_Pct", "Action",
        ]
        return pairs[[c for c in keep if c in pairs.columns]].sort_values(
            ["Jaccard_Similarity", "Shared_Stops"], ascending=False
        ).reset_index(drop=True)

    # Fallback if bridge CSV is absent: length + stop similarity
    valid = master.dropna(subset=["route_length_km", "unique_stops"]).copy()
    rows = []
    for (city, rtype), grp in valid.groupby(["source_dataset", "route_type"]):
        recs = grp.head(120).reset_index(drop=True)
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                r1, r2 = recs.iloc[i], recs.iloc[j]
                l1, l2 = float(r1["route_length_km"]), float(r2["route_length_km"])
                if min(l1, l2) <= 0:
                    continue
                if abs(l1 - l2) / max(l1, l2) <= 0.15 and abs(r1["unique_stops"] - r2["unique_stops"]) / max(r1["unique_stops"], r2["unique_stops"], 1) <= 0.20:
                    rows.append({
                        "City": city,
                        "Route_1": str(r1["route_id"]),
                        "Route_2": str(r2["route_id"]),
                        "Route_Type": rtype,
                        "Length_Diff_Pct": round(abs(l1 - l2) / max(l1, l2) * 100, 1),
                        "Action": "Review potential merge (length/stop proxy)",
                    })
    return pd.DataFrame(rows)
def compute_kmeans_sweep(df: pd.DataFrame, features: list[str], k_min: int = 2, k_max: int = 8) -> pd.DataFrame:
    """Compute Elbow inertia and Silhouette scores across K values."""
    vals = df[features].apply(pd.to_numeric, errors="coerce").dropna(how="all")
    if len(vals) < 4:
        return pd.DataFrame()
    mat = StandardScaler().fit_transform(SimpleImputer(strategy="median").fit_transform(vals))
    sample_idx = np.random.RandomState(42).choice(len(mat), size=min(2500, len(mat)), replace=False)
    rows = []
    for k in range(k_min, min(k_max + 1, len(mat))):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(mat)
        sil = silhouette_score(mat[sample_idx], labels[sample_idx]) if len(np.unique(labels[sample_idx])) > 1 else 0.0
        rows.append({"K": k, "Inertia": round(float(km.inertia_), 1), "Silhouette_Score": round(float(sil), 4)})
    return pd.DataFrame(rows)
def run_dbscan_geo_stops(stops: pd.DataFrame, eps_km: float = 0.5, min_samples: int = 5) -> pd.DataFrame:
    """Run Haversine DBSCAN on stop coordinates (Notebook 4 Cells 37-41)."""
    if stops.empty or not {"stop_lat", "stop_lon"}.issubset(stops.columns):
        return pd.DataFrame()
    geo = stops.copy()
    geo["stop_lat"] = pd.to_numeric(geo["stop_lat"], errors="coerce")
    geo["stop_lon"] = pd.to_numeric(geo["stop_lon"], errors="coerce")
    geo = geo.dropna(subset=["stop_lat", "stop_lon"])
    geo = geo[geo["stop_lat"].between(-90, 90) & geo["stop_lon"].between(-180, 180)].copy()
    if len(geo) < min_samples:
        return pd.DataFrame()
    # Cap at 20,000 stops for responsive browser rendering if needed
    if len(geo) > 20000:
        geo = geo.sample(n=20000, random_state=42).copy()
    coords = np.radians(geo[["stop_lat", "stop_lon"]].to_numpy())
    earth_km = 6371.0088
    db = DBSCAN(eps=eps_km / earth_km, min_samples=min_samples, metric="haversine", algorithm="ball_tree")
    geo["DBSCAN_Cluster"] = db.fit_predict(coords)
    return geo
def compute_shap_importance(trained: dict[str, Any], sample_n: int = 100) -> tuple[pd.DataFrame, np.ndarray | None, pd.DataFrame | None]:
    """Compute global & sample-level SHAP values for the selected regression model."""
    reg_model = trained["selected_reg_model"]
    fitted = reg_model.regressor_ if hasattr(reg_model, "regressor_") else reg_model
    pre = fitted.named_steps["preprocessor"]
    est = fitted.named_steps["model"]
    feature_names = pre.get_feature_names_out()
    data = trained["data"]
    sample = data[MODEL_FEATURES].sample(n=min(sample_n, len(data)), random_state=42)
    Xt = pre.transform(sample)
    if hasattr(Xt, "toarray"):
        Xt = Xt.toarray()
    if HAS_SHAP:
        try:
            explainer = shap.TreeExplainer(est)
            vals = explainer.shap_values(Xt)
            if isinstance(vals, list):
                vals = vals[0]
            imp = pd.DataFrame({
                "Feature": feature_names,
                "Mean_Absolute_SHAP": np.abs(vals).mean(axis=0),
            }).sort_values("Mean_Absolute_SHAP", ascending=False).reset_index(drop=True)
            return imp, vals, sample.reset_index(drop=True)
        except Exception:
            pass
    # Fallback to model.feature_importances_
    importances = getattr(est, "feature_importances_", np.zeros(len(feature_names)))
    imp = pd.DataFrame({
        "Feature": feature_names,
        "Mean_Absolute_SHAP": importances,
    }).sort_values("Mean_Absolute_SHAP", ascending=False).reset_index(drop=True)
    return imp, None, sample.reset_index(drop=True)