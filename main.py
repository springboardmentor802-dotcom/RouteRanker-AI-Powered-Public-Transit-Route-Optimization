
from pathlib import Path
import pandas as pd

# RouteRanker project folder
PROJECT_DIR = Path(__file__).resolve().parent

# Bengaluru GTFS data folder
DATA_DIR = PROJECT_DIR

print("RouteRanker - Milestone 1")
print("-" * 35)

# GTFS files to check
files = [
    "routes.txt",
    "trips.txt",
    "stops.txt",
    "stop_times.txt",
    "calendar.txt",
]

for filename in files:
    file_path = DATA_DIR / filename

    if file_path.exists():
        df = pd.read_csv(file_path)
        print(f"\n{filename}")
        print(f"Rows: {len(df)}")
        print(f"Columns: {list(df.columns)}")
    else:
        print(f"\nFile not found: {filename}")

print("\nData check completed.")

# Basic data quality checks
print("\n--- DATA QUALITY CHECK ---")

for filename in files:
    file_path = DATA_DIR / filename

    if file_path.exists():
        df = pd.read_csv(file_path)

        print(f"\n{filename}")
        print("Missing values:", df.isnull().sum().sum())
        print("Duplicate rows:", df.duplicated().sum())


# Data quality check
print("\n--- DATA QUALITY CHECK ---")

for filename in files:
    file_path = DATA_DIR / filename

    if file_path.exists():
        df = pd.read_csv(file_path)

        print(f"\nFile: {filename}")
        print("Missing values:", df.isnull().sum().sum())
        print("Duplicate rows:", df.duplicated().sum())

        
# Find missing values by column in stops.txt
print("\n--- STOPS MISSING VALUES BY COLUMN ---")

stops_path = DATA_DIR / "stops.txt"

if stops_path.exists():
    stops_df = pd.read_csv(stops_path)

    missing_by_column = stops_df.isnull().sum()
    missing_by_column = missing_by_column[missing_by_column > 0]

    print(missing_by_column.sort_values(ascending=False))

    print("\nTotal stops:", len(stops_df))
    print("Total columns:", len(stops_df.columns))

    
# Clean GTFS data and save processed copies
print("\n--- SAVING CLEANED DATA ---")

PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

for filename in files:
    file_path = DATA_DIR / filename

    if file_path.exists():
        df = pd.read_csv(file_path)

        # Remove exact duplicate rows, if any
        df = df.drop_duplicates()

        # Remove rows missing essential identifiers
        if filename == "routes.txt" and "route_id" in df.columns:
            df = df.dropna(subset=["route_id"])

        elif filename == "trips.txt" and "trip_id" in df.columns:
            df = df.dropna(subset=["trip_id", "route_id"])

        elif filename == "stops.txt" and "stop_id" in df.columns:
            df = df.dropna(subset=["stop_id"])

        elif filename == "stop_times.txt":
            essential = ["trip_id", "stop_id", "stop_sequence"]
            essential = [c for c in essential if c in df.columns]
            df = df.dropna(subset=essential)

        output_path = PROCESSED_DIR / filename
        df.to_csv(output_path, index=False)

        print(f"{filename}: saved {len(df)} rows")

print("\nCleaned files saved in data/processed")


# Route profile: number of trips per route
print("\n--- ROUTE PROFILE ---")

processed_dir = PROJECT_DIR / "data" / "processed"

routes_df = pd.read_csv(processed_dir / "routes.txt")
trips_df = pd.read_csv(processed_dir / "trips.txt")

route_trip_counts = (
    trips_df.groupby("route_id")
    .size()
    .reset_index(name="trip_count")
)

route_profile = routes_df.merge(
    route_trip_counts,
    on="route_id",
    how="left"
)

route_profile["trip_count"] = (
    route_profile["trip_count"].fillna(0).astype(int)
)

route_profile.to_csv(
    processed_dir / "route_profile.csv",
    index=False
)

print("Total routes:", len(route_profile))
print("Routes with trips:", (route_profile["trip_count"] > 0).sum())
print("\nTop 10 routes by trip count:")
print(
    route_profile[
        ["route_id", "route_long_name", "trip_count"]
    ]
    .sort_values("trip_count", ascending=False)
    .head(10)
    .to_string(index=False)
)

print("\nSaved: data/processed/route_profile.csv")


# Time-of-day features from GTFS stop times
print("\n--- TIME FEATURES ---")

processed_dir = PROJECT_DIR / "data" / "processed"
stop_times_df = pd.read_csv(processed_dir / "stop_times.txt")

# Sort each trip's stops by stop sequence
stop_times_df = stop_times_df.sort_values(
    ["trip_id", "stop_sequence"]
)

# Use the first stop time for each trip
first_stops = stop_times_df.drop_duplicates(
    subset=["trip_id"],
    keep="first"
).copy()

# Extract hour from HH:MM:SS
first_stops["hour_of_day"] = pd.to_numeric(
    first_stops["arrival_time"]
    .astype(str)
    .str.split(":")
    .str[0],
    errors="coerce"
)

# Categorize time of day
def time_period(hour):
    if pd.isna(hour):
        return "Unknown"
    elif 6 <= hour < 10:
        return "Morning Peak"
    elif 10 <= hour < 16:
        return "Midday"
    elif 16 <= hour < 20:
        return "Evening Peak"
    else:
        return "Other"

first_stops["time_period"] = first_stops["hour_of_day"].apply(
    time_period
)

first_stops.to_csv(
    processed_dir / "trip_time_features.csv",
    index=False
)

print("Trips with time features:", len(first_stops))
print("\nTrips by time period:")
print(first_stops["time_period"].value_counts())
print("\nSaved: data/processed/trip_time_features.csv")


# Check GTFS service calendar
print("\n--- SERVICE CALENDAR CHECK ---")

calendar_path = processed_dir / "calendar.txt"
calendar_df = pd.read_csv(calendar_path)

print("Calendar rows:", len(calendar_df))
print("Calendar columns:", list(calendar_df.columns))

day_columns = [
    "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday"
]

for col in day_columns:
    if col in calendar_df.columns:
        print(f"{col}: {calendar_df[col].value_counts().to_dict()}")

print("\nCalendar date range:")
if "start_date" in calendar_df.columns and "end_date" in calendar_df.columns:
    print("Start:", calendar_df["start_date"].min())
    print("End:", calendar_df["end_date"].max())


# STEP 2: Create hourly route features

print("\n--- HOURLY ROUTE FEATURES ---")

stop_times = pd.read_csv(
    DATA_DIR / "stop_times.txt",
    usecols=["trip_id", "arrival_time", "departure_time"]
)

trips = pd.read_csv(
    DATA_DIR / "trips.txt",
    usecols=["route_id", "trip_id"]
)

# Use departure time; GTFS times may exceed 24:00
time_values = stop_times["departure_time"].fillna(
    stop_times["arrival_time"]
)

stop_times["hour"] = pd.to_numeric(
    time_values.astype(str).str.split(":").str[0],
    errors="coerce"
)

hourly = stop_times.dropna(subset=["hour"]).merge(
    trips,
    on="trip_id",
    how="inner"
)

hourly["hour"] = hourly["hour"].astype(int)

hourly_profile = (
    hourly.groupby(["route_id", "hour"])
    .size()
    .reset_index(name="stop_event_count")
)

output_dir = PROJECT_DIR / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

hourly_profile.to_csv(
    output_dir / "hourly_route_profile.csv",
    index=False
)

print("Hourly profile saved!")
print("Rows:", len(hourly_profile))
print(hourly_profile.head(10))


# STEP 3: Weekday and weekend features

print("\n--- WEEKDAY / WEEKEND FEATURES ---")

calendar_file = DATA_DIR / "calendar.txt"

calendar_df = pd.read_csv(calendar_file)

days = [
    "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday"
]

for day in days:
    if day not in calendar_df.columns:
        calendar_df[day] = 0

calendar_df["weekday_service"] = calendar_df[
    ["monday", "tuesday", "wednesday", "thursday", "friday"]
].sum(axis=1)

calendar_df["weekend_service"] = calendar_df[
    ["saturday", "sunday"]
].sum(axis=1)

calendar_df["service_type"] = calendar_df.apply(
    lambda row: (
        "Both"
        if row["weekday_service"] > 0 and row["weekend_service"] > 0
        else "Weekday"
        if row["weekday_service"] > 0
        else "Weekend"
        if row["weekend_service"] > 0
        else "Inactive"
    ),
    axis=1
)

calendar_df.to_csv(
    PROJECT_DIR / "data" / "processed" / "calendar_features.csv",
    index=False
)

print("Calendar features saved!")
print(calendar_df["service_type"].value_counts())

# STEP 4: Generate Milestone 1 summary report

print("\n--- MILESTONE 1 SUMMARY ---")

processed_dir = PROJECT_DIR / "data" / "processed"
reports_dir = PROJECT_DIR / "reports"
reports_dir.mkdir(parents=True, exist_ok=True)

route_profile = pd.read_csv(
    processed_dir / "route_profile.csv"
)
hourly_profile = pd.read_csv(
    processed_dir / "hourly_route_profile.csv"
)
calendar_features = pd.read_csv(
    processed_dir / "calendar_features.csv"
)

report = f"""
RouteRanker - Milestone 1 Data Summary
======================================

Route profile rows: {len(route_profile)}
Routes with scheduled trips: {(route_profile['trip_count'] > 0).sum()}
Hourly route profile rows: {len(hourly_profile)}
Calendar service records: {len(calendar_features)}

Data source: BMTC GTFS schedule data
Passenger counts: Not available in the current dataset.
Note: Scheduled trips and stop events do not represent passenger demand.
"""

report_path = reports_dir / "milestone1_report.txt"
report_path.write_text(report, encoding="utf-8")

print(report)
print("Report saved:", report_path)

