# Week 1 Documentation – RouteRanker

## Delhi GTFS Collection, Inventory and Data Quality Assessment

### 1. Objective

The objective of this milestone was to establish and validate the transit-data foundation for RouteRanker. The current project scope is limited to Delhi because the Delhi dataset is the project feed supported by the observed passenger-ticketing data used in the subsequent analysis.

### 2. Project Data Scope

The active GTFS source is `dataset/bus`, which contains the combined Delhi Transport Corporation (DTC) and Delhi Integrated Multi-Modal Transit System (DIMTS) bus feed.

The project also uses a separate October 2026 Delhi ticketing dataset for later passenger analysis. The ticketing source is documented separately from GTFS because it records ticket transactions rather than scheduled transit operations.

### 3. GTFS Structure

The principal GTFS files examined were:

- `routes.txt` – route identifiers and route information.
- `trips.txt` – trips associated with routes and service IDs.
- `stops.txt` – stop identifiers, names and available location information.
- `stop_times.txt` – scheduled arrival and departure events for trips.
- `calendar.txt` – service operating days and date ranges.

The current Delhi feed does not contain `calendar_dates.txt` or `shapes.txt`. Their absence is recorded as a source-data limitation rather than treated as proof of a validation failure.

### 4. Delhi GTFS Inventory

The validated feed contains:

| GTFS file | Records |
|---|---:|
| `routes.txt` | 2,403 |
| `trips.txt` | 89,393 |
| `stops.txt` | 10,559 |
| `stop_times.txt` | 3,724,320 |
| `calendar.txt` | 1 |

The feed has one service ID in its service calendar. The calendar indicates service across weekdays and weekends.

### 5. Structural Data Quality Checks

The current Delhi feed was checked for identifier uniqueness and referential integrity.

The validation found:

- 2,403 unique route IDs, with no duplicate route IDs.
- 89,393 unique trip IDs, with no duplicate trip IDs.
- 10,559 unique stop IDs, with no duplicate stop IDs.
- No trip-to-route references pointing to missing routes.
- No trip-to-service references pointing to missing service IDs.
- No stop-time-to-trip references pointing to missing trips.
- No stop-time-to-stop references pointing to missing stops.

These results establish that the checked identifiers and references are internally consistent. They do not establish that every scheduled trip was operated in reality.

### 6. Validation Interpretation

GTFS is a representation of planned transit service. Scheduled arrival and departure times must not be described as observed vehicle movements or actual operating performance without independent operational evidence.

The absence of `calendar_dates.txt` and `shapes.txt` is retained as a limitation when interpreting service dates and route geometry.

### 7. Week 1 Deliverables

The principal outputs and sources for this milestone are:

1. Delhi combined DTC/DIMTS GTFS source under `dataset/bus`.
2. GTFS route, trip, stop and stop-time inventory.
3. Identifier uniqueness and cross-file reference validation.
4. The Delhi data-source and validation evidence documented in `reports/DELHI_FINAL_PROJECT_REPORT.md`.

Historical feeds for other cities remain in the repository but are outside the current Delhi-only project scope.

### 8. Outcome

The Delhi GTFS feed passed the documented identifier uniqueness and referential-integrity checks. Its inventory and source limitations are established for the subsequent feature-engineering, exploratory analysis and modelling stages.

### 9. Next Steps

The next milestone focuses on preparing the Delhi schedule data, validating trip-time sequences, engineering route-level features and conducting exploratory analysis. Observed ticketing data is incorporated as a separate evidence source and is not inferred from the GTFS schedule.
