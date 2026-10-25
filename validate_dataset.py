
from pathlib import Path
import csv

DATASET = Path("dataset")

required_files = [
    "stops.txt",
    "routes.txt",
    "trips.txt",
    "stop_times.txt"
]

if not DATASET.exists():
    print("ERROR: The dataset folder was not found.")
    print("Expected location:", DATASET.resolve())
else:
    cities = [folder for folder in DATASET.iterdir()
              if folder.is_dir()]

    print("City folders found:", len(cities))

    for city in cities:
        print(f"\nChecking city: {city.name}")

        for filename in required_files:
            path = city / filename

            if not path.exists():
                print(f"MISSING: {filename}")
                continue

            with open(path, encoding="utf-8-sig",
                      newline="") as file:
                reader = csv.DictReader(file)
                columns = reader.fieldnames or []
                rows = sum(1 for _ in reader)

            print(f"FOUND: {filename} | Rows: {rows}")
            print("Columns:", columns)

            if rows == 0:
                print("WARNING: This file has no data rows.")
