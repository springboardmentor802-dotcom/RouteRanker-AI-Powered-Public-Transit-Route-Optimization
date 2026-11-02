# RouteRanker

## AI-Powered Public Transit Route Optimization

RouteRanker explores public-transit schedule data in **General Transit
Feed Specification (GTFS)** format. The project uses data analysis and
Python-based tools to inspect transit routes, trips, stops, stop times,
and scheduled service patterns across multiple city feeds.

The current work focuses on building a reliable data-analysis pipeline
and testing schedule-based route search. The project is still under
development; results should be interpreted as analysis of published
schedules, not as live traffic predictions.

## Project goals

-   Load and inspect GTFS datasets from multiple transit feeds.
-   Validate key identifiers and relationships between routes, trips,
    stops, and stop times.
-   Perform exploratory data analysis (EDA) to understand data coverage
    and scheduled service patterns.
-   Engineer route-level and trip-level features for comparison.
-   Explore route clustering as a way to group routes with similar
    characteristics.
-   Test route-search logic using stop sequences and scheduled
    arrival/departure times.

## Current progress

-   **Dataset validation:** Validation scripts check dataset folders and
    common GTFS relationships, including missing references and
    duplicate identifiers.
-   **EDA:** Scripts generate dataset summaries and visualizations for
    scheduled activity, distance, duration, and route features.
-   **Feature engineering:** Route-feature tables and prepared feature
    outputs have been generated for multiple feeds.
-   **Clustering:** Route-clustering scripts and outputs are available
    for multiple datasets.
-   **Route search:** A Telangana route-search test was run using
    scheduled stop times. One tested example was Charminar to City
    College, where a direct scheduled trip was found with a four-minute
    timetable interval.
-   **Still to validate:** Travel-time calculations need further checks,
    and the same end-to-end route-search validation has not yet been
    established for every city dataset.

## Data sources and coverage

The working data includes multiple GTFS feeds, with folders and
processed outputs associated with datasets such as:

-   Ahmedabad
-   Bengaluru
-   Chennai
-   Delhi
-   Kochi
-   Mumbai
-   Pune
-   Rajkot
-   Telangana
-   Other feed folders present in the local dataset collection

Dataset names may reflect the original downloaded feed or folder name.
Feed coverage and available files can differ between datasets.

**Raw GTFS files are not included in this repository commit.** They are
excluded to avoid committing large source datasets. Obtain the
appropriate datasets from their original providers and place them in the
expected local `dataset/` directory before running scripts that require
raw data. Always follow the source provider's terms and attribution
requirements.

## Repository structure

``` text
RouteRanker-Team/
├── dataset/                         # Local raw GTFS feeds (not committed)
├── processed_data/
│   ├── *_route_features.csv         # Generated route-feature tables
│   ├── *_prepared_features.csv      # Prepared feature data, where available
│   ├── clustering_results/          # Cluster assignments, profiles, and plots
│   └── eda_charts/                  # EDA charts and review outputs
├── check_gtfs_quality.py            # GTFS quality checks
├── check_trip_durations.py          # Trip-duration inspection
├── cluster_routes.py                # Route clustering
├── eda_dataset.py                   # Dataset-level EDA
├── eda_features.py                  # Feature-level EDA
├── feature_engineering.py           # Feature generation
├── find_direct_routes.py            # Direct-route search utilities
├── inspect_gtfs_times.py            # GTFS time inspection
├── inspect_one_trip.py              # Inspect a selected trip
├── inspect_suspicious_trips.py      # Investigate suspicious trip records
├── preprocess_data.py               # Data preprocessing
├── route_search.py                  # Route-search test
├── route_search_telangana_backup.py # Backup of Telangana route search
├── validate_dataset.py              # Dataset inventory/validation
├── validate_stop_times.py           # Stop-time validation
└── README.md
```

The exact local folder contents may vary as development continues.
Generated files in `processed_data/` are analysis outputs, not original
GTFS source files.

## GTFS files used

The scripts may work with the following standard GTFS tables when they
are present in a feed:

  -----------------------------------------------------------------------
  File                                Purpose
  ----------------------------------- -----------------------------------
  `agency.txt`                        Transit agency information and time
                                      zone

  `calendar.txt`                      Regular service days and validity
                                      dates

  `calendar_dates.txt`                Added or removed service dates,
                                      when provided

  `routes.txt`                        Route and agency identifiers and
                                      route types

  `trips.txt`                         Trips associated with routes and
                                      service IDs

  `stops.txt`                         Stop identifiers, names, and
                                      coordinates

  `stop_times.txt`                    Scheduled arrivals, departures, and
                                      stop sequence

  `shapes.txt`                        Geographic path points, when
                                      provided

  `fare_attributes.txt`,              Fare information, when provided
  `fare_rules.txt`                    

  `feed_info.txt`                     Feed publisher and version details,
                                      when provided
  -----------------------------------------------------------------------

Not every feed contains every optional file. The presence and
completeness of a file should be checked before using it in an analysis.

## Telangana dataset snapshot

The initial EDA for the Telangana TGSRTC feed recorded:

  Item                      Count
  ------------------- -----------
  Stops                     5,028
  Routes                    1,031
  Trips                    44,892
  Stop-time records     1,132,807

The reviewed Telangana feed used route type `3` for its 1,031 route
records. The dataset's service calendar covered all seven days of the
week for the recorded validity period. These are feed-level observations
and should be rechecked if the source data is updated.

## Data validation

The validation workflow checks for common structural problems,
including:

-   Duplicate stop, route, or trip identifiers.
-   Missing references between trips and routes.
-   Missing references between stop-time records and trips or stops.
-   Missing stop coordinates.
-   Trips without associated stop-time records.
-   Dataset inventory and calendar coverage.

For the Telangana feed reviewed during development, the quality checks
reported no duplicate stop, route, or trip IDs, no unknown references in
the tested relationships, no missing stop coordinates, and no trips
without stop-time records. These findings apply to the checked feed and
are not a guarantee that every dataset is error-free.

When combining multiple feeds, retain the source-feed identifier in
joins and grouping where possible. IDs from different feeds may overlap
and should not automatically be treated as globally unique.

## Feature engineering and exploratory analysis

The current processed outputs include route-level feature tables,
prepared Telangana features, route-cluster assignments, cluster
profiles, and EDA charts. These outputs support investigation of:

-   Scheduled trip and stop patterns.
-   Route-level comparisons.
-   Trip duration and distance distributions where those values can be
    derived.
-   Scheduled stop activity by hour.
-   Route clusters and their feature profiles.
-   Records that may need additional quality review.

Feature definitions and assumptions should be checked in the relevant
Python script before interpreting a generated column. A feature or chart
is useful for exploration, but does not by itself establish service
quality or passenger demand.

## Route search and travel-time interpretation

The Telangana route-search test examined scheduled trips between
selected stops. For example, a direct scheduled trip was found from
Charminar to City College with a timetable interval of approximately
four minutes.

This is a **scheduled timetable result**, not a measurement of actual
journey time. GTFS schedules do not by themselves provide real-time
traffic, delays, passenger counts, or observed travel times. Stop names
can also occur more than once, so searches should use stop IDs and
verify the selected stop.

Further validation should compare calculated durations with the source
stop times, account for GTFS times that extend beyond `24:00:00`, check
stop sequence ordering, and test multiple routes and datasets.

## Running the project

1.  Install Python and create a virtual environment.
2.  Install the Python packages imported by the script you intend to
    run.
3.  Download the relevant GTFS feed and place its extracted files under
    the expected local `dataset/` directory.
4.  Check the script's configured input path before running it.
5.  Run the appropriate script from the repository root.

Example commands in PowerShell:

``` powershell
python validate_dataset.py
python check_gtfs_quality.py
python eda_dataset.py
python feature_engineering.py
python cluster_routes.py
python route_search.py
```

These scripts may have dataset-specific paths or assumptions. Review the
configuration at the top of a script and adjust it for the feed you want
to analyze. Run validation before relying on generated features or
route-search results.

## Limitations

-   The analysis primarily uses scheduled GTFS data.
-   Real-time traffic, delays, passenger counts, and observed journey
    times have not been established by the current findings.
-   GTFS feeds differ in completeness, naming, time formats, and
    service-calendar structure.
-   A high number of shared stops does not prove two routes are
    duplicates or inefficient.
-   A low scheduled trip count does not prove low passenger demand.
-   Stop density does not directly measure accessibility or service
    quality.
-   Clustering results depend on selected features, preprocessing, and
    parameter choices; they require interpretation and validation.
-   Multi-city support and travel-time validation are ongoing tasks.
- **Delhi GTFS data:** 7,904 out of 16,562 trips (47.72%) have no corresponding stop-time records. These trips cannot be used for analyses requiring stop-level information.
- **Passenger data:** Passenger counts are not available in the collected GTFS feeds. Scheduled departures represent service frequency, not actual passenger demand.

## Next steps

-   Complete travel-time validation against GTFS stop-time sequences.
-   Test route search consistently across the available city feeds.
-   Document script inputs, outputs, and required dependencies.
-   Review clustering quality and feature assumptions.
-   Improve reproducibility by centralizing dataset paths and
    configuration.

## Project status

RouteRanker is an active development project. The repository currently
contains analysis and validation scripts plus processed outputs. Results
should be treated as exploratory until the remaining validation steps
are completed.
