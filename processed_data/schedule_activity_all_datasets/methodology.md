# All-Dataset GTFS Schedule Activity Methodology

## Purpose
This pipeline calculates route-hour scheduled stop activity from GTFS
schedule records across ten dataset folders.

## Important interpretation
The results are GTFS schedule-derived proxies. They are NOT observed
passenger counts, boardings, alightings, ridership, occupancy, or
passenger demand.

All output rows use:
- data_type = GTFS_schedule_derived_proxy
- passenger_count_available = False

## Measures
- scheduled_stop_events: number of scheduled stop-time records in a
  route, clock-hour, service-day-offset and day-type group.
- scheduled_stop_activity_index: sum of normalized scheduled stop
  activity weights. Each stop's weight is based on its share of the
  dataset's maximum scheduled stop-event count.
- scheduled_trip_starts: number of trips whose first usable stop event
  occurs in that group.
- clock_hour: hour of day, from 0 through 23.
- service_day_offset: number of 24-hour periods after the GTFS
  service-day start.

## GTFS times
GTFS times above 24:00:00 are retained and interpreted as service-day
continuations. They are not automatically treated as invalid.

## Calendar
Weekday and weekend flags are derived from calendar.txt weekday flags.
The pipeline reports base calendar date ranges. It does not expand
every calendar service into individual operating dates.

## Dataset-specific scope and quality rules
- Chennai: MTC bus routes only. CMRL Metro and Southern Railway are
  outside this bus analysis. The 1,388 non-MTC trip records are
  recorded as out-of-scope exclusions, not data-quality failures.
- Delhi DTC: 7,904 trip records have no matching stop_times.txt
  records and are excluded from activity aggregation. The remaining
  8,658 trips have usable stop-time events.
- Ahmedabad: exclude trips whose calculated duration exceeds 24 hours
  AND whose maximum consecutive stop-time gap exceeds 6 hours.
- Telangana: exclude trips whose calculated duration exceeds 48 hours.
- Other datasets: no duration-based exclusion is applied by this
  pipeline. Trips without usable stop-time events and trips with
  negative calculated durations are excluded as data-quality failures.

The Ahmedabad and Telangana thresholds are dataset-specific
heuristics based on the observed anomalies. They are not GTFS rules.

## Weight limitation
The scheduled stop activity weight is calculated from scheduled
stop-event frequency. It has not been validated against observed
passenger counts. It must not be interpreted as a passenger estimate.

## Important limitations
- GTFS schedules describe planned service, not necessarily operated
  service.
- The pipeline does not contain observed passenger counts.
- Calendar flags describe service patterns, not actual daily operations.
- Weekday/weekend output rows are schedule-pattern summaries, not
  measured average daily passenger or vehicle activity.
- The unidentified operator represented by the `bus` folder retains
  its folder name as its dataset identity.
