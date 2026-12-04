import time
import pandas as pd
import json
from pathlib import Path

t0 = time.time()
raw_dir = Path("data/raw")
routes = pd.read_csv(raw_dir / "routes.txt")
trips = pd.read_csv(raw_dir / "trips.txt")
stops = pd.read_csv(raw_dir / "stops.txt")
stop_times = pd.read_csv(raw_dir / "stop_times.txt", usecols=["trip_id", "stop_id", "stop_sequence"])
preds = pd.read_csv("outputs/inference/route_predictions.csv")

opt_df = pd.read_csv("outputs/optimization/route_optimization_suggestions.csv") if Path("outputs/optimization/route_optimization_suggestions.csv").exists() else pd.DataFrame()
opt_dict = {}
if not opt_df.empty:
    for _, r in opt_df.iterrows():
        rid = str(r["route_id"])
        if rid not in opt_dict:
            opt_dict[rid] = {
                "type": str(r.get("recommendation_type", "")),
                "priority": str(r.get("priority_level", "Medium")),
                "justification": str(r.get("justification", ""))
            }

print(f"Loaded files in {time.time()-t0:.2f}s")

# Build stop coordinate lookup dictionary
stop_dict = {}
for _, row in stops.iterrows():
    stop_dict[str(row["stop_id"])] = {
        "name": str(row["stop_name"]),
        "lat": float(row["stop_lat"]),
        "lon": float(row["stop_lon"])
    }

# Build predictions lookup
pred_dict = {}
for _, row in preds.iterrows():
    pred_dict[str(row["route_id"])] = {
        "performance": str(row.get("predicted_performance", "Balanced")),
        "confidence": float(row.get("prediction_confidence", 0.95)),
        "cluster": int(row.get("kmeans_cluster", 0)),
        "total_trips": int(row.get("total_trips", 0)),
        "coverage_km": float(row.get("route_coverage_km", 0.0))
    }

# Find representative trip per route (the trip with the highest number of stops)
# Group stop_times by trip_id to count stops
trip_stop_counts = stop_times.groupby("trip_id").size().reset_index(name="stop_count")
trips_with_counts = trips[["route_id", "trip_id"]].merge(trip_stop_counts, on="trip_id", how="inner")

# For each route_id, pick the trip_id with max stop_count
best_trips = trips_with_counts.sort_values("stop_count", ascending=False).drop_duplicates(subset=["route_id"])
best_trip_ids = set(best_trips["trip_id"])
trip_to_route = dict(zip(best_trips["trip_id"], best_trips["route_id"]))

print(f"Found best trips for {len(best_trips)} routes in {time.time()-t0:.2f}s")

# Filter stop_times to only best trips and sort by stop_sequence
best_st = stop_times[stop_times["trip_id"].isin(best_trip_ids)].sort_values(["trip_id", "stop_sequence"])

# Group stops by trip_id
routes_geometry = {}
for trip_id, group in best_st.groupby("trip_id"):
    route_id = str(trip_to_route[trip_id])
    coords = []
    route_stops = []
    for _, r in group.iterrows():
        sid = str(r["stop_id"])
        if sid in stop_dict:
            sinfo = stop_dict[sid]
            coords.append([sinfo["lat"], sinfo["lon"]])
            route_stops.append({
                "stop_id": sid,
                "name": sinfo["name"],
                "lat": sinfo["lat"],
                "lon": sinfo["lon"],
                "seq": int(r["stop_sequence"])
            })
    
    if coords:
        p_info = pred_dict.get(route_id, {"performance": "Balanced", "confidence": 1.0, "cluster": 1, "total_trips": 20, "coverage_km": 15.0})
        # Find route long name
        r_row = routes[routes["route_id"].astype(str) == route_id]
        r_name = str(r_row["route_long_name"].values[0]) if not r_row.empty else f"Route {route_id}"
        
        routes_geometry[route_id] = {
            "route_id": route_id,
            "route_name": r_name,
            "performance": p_info["performance"],
            "confidence": p_info["confidence"],
            "cluster": p_info["cluster"],
            "total_trips": p_info["total_trips"],
            "coverage_km": p_info["coverage_km"],
            "stop_count": len(coords),
            "coordinates": coords,
            "stops": route_stops,
            "recommendation": opt_dict.get(route_id, None)
        }

print(f"Generated geometries for {len(routes_geometry)} routes in {time.time()-t0:.2f}s")
sample_k = list(routes_geometry.keys())[0]
print(f"Sample route {sample_k}: {routes_geometry[sample_k]['route_name']}, {routes_geometry[sample_k]['performance']}, {len(routes_geometry[sample_k]['coordinates'])} coords")

out_file = Path("outputs/route_map_geometries.json")
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(routes_geometry, f)
print(f"Saved to {out_file} ({out_file.stat().st_size / (1024*1024):.2f} MB)")

