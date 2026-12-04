"""
backend/app.py
RouteRanker FastAPI Backend Application
Exposes RESTful endpoints for dashboard metrics, ML predictions, clustering analytics,
optimization recommendations, GTFS file validation, and CSV reports.
"""

from pathlib import Path
import sys
from typing import List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, UploadFile, File, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel

from backend.services.data_service import data_service
from backend.services.ml_service import ml_service
from backend.services.gtfs_service import gtfs_service

app = FastAPI(
    title="RouteRanker API",
    description="Backend API for RouteRanker Transit Analytics & AI Route Optimization",
    version="1.0.0"
)

# Enable CORS for React frontend (Vite default: http://localhost:5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RouteFeatureInput(BaseModel):
    total_trips: float = 24.0
    unique_stops: float = 38.0
    scheduled_service_frequency: float = 24.0
    morning_service_count: float = 6.0
    afternoon_service_count: float = 8.0
    evening_service_count: float = 7.0
    night_service_count: float = 3.0
    mean_headway_minutes: float = 18.5
    peak_headway_minutes: float = 12.0
    mean_trip_duration_minutes: float = 55.0
    mean_operating_speed_kmh: float = 22.5

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "RouteRanker Backend API",
        "version": "1.0.0"
    }

@app.get("/api/overview")
def get_overview():
    """Retrieve network summary KPIs and distribution metrics for Dashboard Overview."""
    return data_service.get_overview_summary()

@app.get("/api/clustering")
def get_clustering():
    """Retrieve K-Means and DBSCAN cluster metrics, archetypes, and outlier analysis."""
    return data_service.get_clustering_data()

@app.get("/api/predictions")
def get_predictions(
    search: str = Query("", description="Search by route ID or name"),
    category: str = Query("all", description="Filter by Balanced, Overcrowded, Underutilized"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500)
):
    """Retrieve route performance classification predictions and confidence scores."""
    return data_service.get_predictions(search=search, category=category, limit=limit, page=page)

@app.get("/api/models/comparison")
def get_model_comparison():
    """Retrieve comparative metrics between Random Forest and XGBoost classifiers."""
    return ml_service.get_model_comparison_data()

@app.post("/api/predict/route")
def predict_single_route(features: RouteFeatureInput):
    """Real-time inference using trained Random Forest & XGBoost on custom route parameters."""
    return ml_service.predict_route(features.model_dump())

@app.get("/api/optimization")
def get_optimization(
    strategy: str = Query("all", description="Filter by strategy: merge, split, frequency_increase, frequency_reduction"),
    search: str = Query("", description="Search target routes"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500)
):
    """Retrieve AI-driven route optimization suggestions with rationale."""
    return data_service.get_optimization_suggestions(strategy=strategy, search=search, limit=limit, page=page)

@app.get("/api/scenario-comparison")
def get_scenario_comparison():
    """Retrieve baseline vs. optimized simulated network KPIs."""
    return data_service.get_scenario_comparison()

@app.get("/api/map/routes")
def get_map_routes(
    category: str = Query("all", description="Filter by all, overcrowded, balanced, underutilized"),
    search: str = Query("", description="Search by route ID, name, or stop name"),
    cluster: str = Query("all", description="Filter by K-Means cluster ID (0, 1, 2)"),
    recommendation: str = Query("all", description="Filter by AI recommendation type"),
    min_trips: int = Query(0, ge=0, description="Minimum daily trips"),
    sort_by: str = Query("trips_desc", description="Sort order: trips_desc, trips_asc, stops_desc, coverage_desc, name_asc"),
    limit: int = Query(1031, ge=1, le=2000)
):
    """Retrieve spatial route coordinates and performance indicators for map visualization."""
    return data_service.get_map_routes(
        category=category,
        search=search,
        cluster=cluster,
        recommendation=recommendation,
        min_trips=min_trips,
        sort_by=sort_by,
        limit=limit
    )

@app.get("/api/map/route/{route_id}")
def get_map_route_detail(route_id: str):
    """Retrieve detailed coordinates and stop sequence for a single route."""
    detail = data_service.get_map_route_detail(route_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Route '{route_id}' map geometry not found.")
    return detail

@app.post("/api/upload")
async def upload_gtfs_files(files: List[UploadFile] = File(...)):
    """Upload, save, and validate GTFS files (.txt) with column and schema verification."""
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    upload_dir = PROJECT_ROOT / "data" / "uploaded"
    upload_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for file in files:
        content = await file.read()
        res = gtfs_service.validate_file_content(file.filename, content)
        if res.get("valid"):
            # Persist uploaded file to data/uploaded
            save_path = upload_dir / Path(file.filename).name
            save_path.write_bytes(content)
        results.append(res)

    batch_summary = gtfs_service.compute_upload_batch_summary(results)
    batch_summary["saved"] = True
    return batch_summary

@app.get("/api/download/{report_type}")
def download_csv(report_type: str):
    """Download exportable CSV reports (predictions, optimization, scenario, clustering)."""
    content = data_service.get_csv_content(report_type)
    if not content:
        raise HTTPException(status_code=404, detail=f"Report '{report_type}' not found or empty.")
    
    filename = f"routeranker_{report_type}.csv"
    return PlainTextResponse(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# ---------------------------------------------------------------------------
# Serve Production React Frontend (if built)
# ---------------------------------------------------------------------------
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

dist_dir = PROJECT_ROOT / "frontend" / "dist"
if dist_dir.exists():
    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        target_file = dist_dir / full_path
        if target_file.exists() and target_file.is_file():
            return FileResponse(target_file)
        return FileResponse(dist_dir / "index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8000, reload=True)
