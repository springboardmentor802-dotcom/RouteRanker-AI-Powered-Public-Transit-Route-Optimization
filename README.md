# RouteRanker – AI-Powered Public Transit Route Optimization
> **Infosys Springboard Project | Milestones: Week 1 & Week 2 Complete Deliverable**

RouteRanker is an AI-powered public transit route optimization platform designed to evaluate, rank, and optimize urban bus transit networks. 

---

## Progress Overview

- [x] **Week 1: Data Ingestion, Profiling & Relational Architecture**
  - Ingested authentic Hyderabad TGSRTC GTFS feed (1,031 routes, 44,892 trips, 5,028 stops, 1,132,807 stop-times).
  - Data quality audits: confirmed 0 duplicate rows and 0 missing values in core operational fields.
  - Relational integrity verification: 100% passed across all primary-foreign key relationships.
  - Initial 5 exploratory charts in `outputs/visualizations/`.

- [x] **Week 2: Transit Network Modeling & Schedule Analytics**
  - Continuous schedule timestamp parsing and trip duration calculation.
  - Geodesic distance (Haversine formula) and scheduled commercial operating speed ($km/h$) profiling.
  - Headway computation (32,077 consecutive departure intervals) contrasting Morning Peak, Evening Peak, and Off-Peak.
  - Directed transit network graph modeling with **NetworkX** (5,028 nodes, 12,155 directed edges).
  - Quantitative hub identification using **Degree Centrality**, **PageRank**, and **Betweenness Centrality** (identifying Secunderabad, Lingampally, Afzalgunj, CBS, Koti, Tarnaka).
  - 5 advanced analytical visualizations (Charts 06–10 in `outputs/visualizations/`).

- [ ] **Week 3: Feature Engineering, Congestion Risk & AI Multi-Criteria Route Ranking Engine**
- [ ] **Week 4: Model Evaluation & Interactive Streamlit Dashboard Deployment**

---

## Dataset: Hyderabad TGSRTC Bus GTFS
- **Agency:** Telangana State Road Transport Corporation (TGSRTC)
- **Source:** Open Data Telangana (`telangana_opendata_gtfs_tgsrtc_08_february_2026.zip`)
- **Coverage:** Greater Hyderabad Metropolitan Area
- **Validity:** Feed valid across all 7 days of the week (`MTWTFSS`)

### Verified Table Scale
| GTFS Table | Records (Rows) | Attributes (Cols) | Duplicate Rows | Missing Values (%) | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `routes.txt` | **1,031** | 4 | 0 | 0.00% | Distinct bus routes operated across Hyderabad |
| `trips.txt` | **44,892** | 5 | 0 | 0.00% | Individual scheduled bus journeys across routes |
| `stop_times.txt`| **1,132,807** | 6 | 0 | 0.00% | Scheduled arrivals & departures for every stop event |
| `stops.txt` | **5,028** | 6 | 0 | 0.00% | Physical bus stops with latitude & longitude |
| `calendar.txt` | **1** | 10 | 0 | 0.00% | Weekly operating calendar (Mon-Sun active) |
| `agency.txt` | **1** | 5 | 0 | 0.00% | Agency information (TGSRTC, Asia/Kolkata) |
| `feed_info.txt` | **1** | 8 | 0 | 0.00% | Open Data Telangana metadata |

---

## Transit Graph Network Properties (NetworkX)

- **Total Nodes ($|V|$):** 5,028 bus stops
- **Total Directed Edges ($|E|$):** 12,155 directed transit legs
- **Graph Density:** 0.000481 (sparse urban transit topology)
- **Weakly Connected Components:** 1 (100% contiguous network coverage)
- **Largest Strongly Connected Component:** 4,874 stops (96.94% reciprocal connectivity)
- **Top Transfer Interchanges:** Secunderabad (degree 62), Lingampally (degree 56), Patancheruvu (degree 36), Afzalgunj (degree 36), JBS (degree 32), CBS (degree 30), Koti (degree 28).

---

## Project Structure

```text
RouteRanker – AI-Powered Public Transit Route Optimization/
├── data/
│   └── raw/                                # Extracted GTFS text files
│       ├── agency.txt
│       ├── calendar.txt
│       ├── feed_info.txt
│       ├── routes.txt
│       ├── stop_times.txt
│       ├── stops.txt
│       └── trips.txt
├── notebooks/
│   ├── 01_week1_gtfs_exploration.ipynb     # Week 1 Interactive notebook
│   └── 02_week2_network_modeling.ipynb     # Week 2 Interactive graph modeling notebook
├── outputs/
│   ├── inspection_summary.csv              # Week 1 data profiling table
│   ├── inspection_summary.json             # Week 1 schema metadata
│   ├── week1_summary_report.md             # Formal Week 1 mentor report
│   ├── route_performance_metrics.csv       # Week 2 route speeds, headways & durations
│   ├── stop_centrality_metrics.csv         # Week 2 stop degree, betweenness & PageRank
│   ├── week2_network_summary.json          # Week 2 graph topology parameters
│   ├── week2_summary_report.md             # Formal Week 2 mentor report
│   └── visualizations/                     # 10 High-resolution charts
│       ├── 01_dataset_table_sizes.png
│       ├── 02_top_routes_by_trip_frequency.png
│       ├── 03_stops_per_trip_distribution.png
│       ├── 04_top_busiest_bus_stops.png
│       ├── 05_spatial_distribution_stops.png
│       ├── 06_headway_distribution.png
│       ├── 07_peak_vs_offpeak_headways.png
│       ├── 08_commercial_speed_distribution.png
│       ├── 09_network_degree_centrality.png
│       └── 10_transit_network_graph_subgraph.png
├── src/
│   ├── __init__.py
│   ├── data_loader.py                      # GTFS typed loader
│   ├── inspector.py                        # Profiling & relational audits
│   ├── visualizer.py                       # Week 1 visualization module
│   ├── run_inspection.py                   # Week 1 runner
│   ├── schedule_analyzer.py                # Week 2 headway, speed & duration analytics
│   ├── network_graph.py                    # Week 2 NetworkX transit graph module
│   ├── week2_visualizer.py                 # Week 2 visualization module
│   └── run_week2_analysis.py               # Week 2 master runner
└── README.md
```

---

## How to Execute the Pipelines

### 1. Prerequisites
Ensure Python 3.10+ is installed with required packages:
```bash
pip install pandas numpy matplotlib seaborn networkx scipy
```

### 2. Run Week 1 Ingestion & Profiling
```bash
python src/run_inspection.py
```

### 3. Run Week 2 Network Graph Modeling & Schedule Analytics
```bash
python src/run_week2_analysis.py
```

### 4. Interactive Jupyter Notebooks
Launch in VS Code or Jupyter:
- `notebooks/01_week1_gtfs_exploration.ipynb`
- `notebooks/02_week2_network_modeling.ipynb`
