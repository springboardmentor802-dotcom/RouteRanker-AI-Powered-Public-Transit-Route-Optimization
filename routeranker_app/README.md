# RouteRanker dashboard

Streamlit app that finds inefficient bus routes from GTFS data and tests improvements (merge, split, frequency changes).

## Files
- `app.py`: the dashboard (map, KPI cards, clusters, predictions, optimisation scenarios)
- `core.py`: the analysis engine (features, KMeans/DBSCAN, Random Forest/XGBoost, optimisation). No Streamlit code, so it can also be used from a notebook.
- `requirements.txt`: Python packages

## Run it on your computer
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Open the address shown in the terminal (usually http://localhost:8501).
If `streamlit.exe` is blocked by Windows, `python -m streamlit run app.py` (as above) is the way to start it.

## Run it in Google Colab
Use this if your computer blocks Python packages. Put the GTFS files in a Google Drive folder, then:
```python
!pip install -q streamlit
from google.colab import drive; drive.mount('/content/drive')
# upload app.py and core.py to a folder named routeranker_app, then:
import subprocess, time
subprocess.Popen(["streamlit", "run", "routeranker_app/app.py", "--server.port", "8501", "--server.headless", "true"])
time.sleep(8)
!npm install -g localtunnel
import urllib.request
print("Password:", urllib.request.urlopen("https://ipv4.icanhazip.com").read().decode().strip())
!npx localtunnel --port 8501
```
Open the link it prints and enter the printed password.

## Use it
1. In the sidebar open **Data**, choose **Upload GTFS files** (routes, trips, stop_times, stops, calendar) or **Local folder** and type the folder path.
2. Enter the city name and click **Run analysis** (about one minute for a city the size of Delhi).
3. Pick a route, choose an optimisation objective and explore the map, charts and tabs.

## Notes
- Do not commit GTFS data files or the `.venv` folder.
- GTFS has no passenger counts, fleet or cost data, so demand and load are estimates. Optimisation results are simulations.
