"""
run_backend.py
Entrypoint to run the RouteRanker FastAPI Backend server.
Supports both local development and cloud production deployments (via PORT / HOST env vars).
"""

import os
import sys
from pathlib import Path
import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 8000))
    is_dev = os.environ.get("ENV", "development").lower() == "development" and "PORT" not in os.environ

    print("=" * 80)
    print(" STARTING ROUTERANKER FASTAPI BACKEND SERVER")
    print(f" -> REST API Endpoint:      http://{host}:{port}")
    print(f" -> Interactive API Docs:  http://{host}:{port}/docs")
    print(f" -> Mode:                   {'Development (reload)' if is_dev else 'Production'}")
    print("=" * 80)
    uvicorn.run("backend.app:app", host=host, port=port, reload=is_dev)
