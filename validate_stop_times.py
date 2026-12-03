
from pathlib import Path
import pandas as pd

ROOT = Path("dataset")
MIDNIGHT_START = 23 * 3600
MIDNIGHT_END = 1 * 3600
DAY = 24 * 3600


def to_seconds(value):
    if pd.isna(value):
        return None
    try:
        h, m, s = map(int, value.split(":"))
        if h < 0 or not (0 <= m < 60) or not (0 <= s < 60):
            return None
        return h * 3600 + m * 60 + s
    except (ValueError, AttributeError):
        return None


def validate(folder):
    df = pd.read_csv(folder / "stop_times.txt", dtype=str)
    required = {
        "trip_id", "stop_sequence", "stop_id",
        "arrival_time", "departure_time"
    }

    if not required.issubset(df.columns):
        print("Missing columns:", sorted(required - set(df.columns)))
        return

    df["seq"] = pd.to_numeric(df["stop_sequence"], errors="coerce")
    df["arr"] = df["arrival_time"].map(to_seconds)
    df["dep"] = df["departure_time"].map(to_seconds)

    duplicate_pairs = df.duplicated(["trip_id", "seq"]).sum()
    invalid_seq = df["seq"].isna().sum()
    missing_arr = df["arrival_time"].isna().sum()
    missing_dep = df["departure_time"].isna().sum()
    invalid_arr = (df["arrival_time"].notna() & df["arr"].isna()).sum()
    invalid_dep = (df["departure_time"].notna() & df["dep"].isna()).sum()
    over_24_arr = (df["arr"] >= DAY).sum()
    over_24_dep = (df["dep"] >= DAY).sum()

    df = df.sort_values(["trip_id", "seq"], kind="stable")

    bad_arrivals = 0
    bad_departures = 0
    rollover_events = 0
    decreasing_sequences = 0

    # Validate one trip at a time, preserving its stop order.
    for _, trip in df.groupby("trip_id", sort=False):
        seq = trip["seq"].dropna()
        if (seq.diff().dropna() <= 0).any():
            decreasing_sequences += 1

        offset = 0
        previous_event = None
        previous_raw = None

        for row in trip.itertuples(index=False):
            arrival = row.arr
            departure = row.dep

            for raw, event_type in (
                (arrival, "arrival"),
                (departure, "departure"),
            ):
                if raw is None:
                    continue

                adjusted = raw + offset

                if previous_event is not None and adjusted < previous_event:
                    midnight_rollover = (
                        previous_raw is not None
                        and previous_raw >= MIDNIGHT_START
                        and raw <= MIDNIGHT_END
                    )

                    if midnight_rollover:
                        offset += DAY
                        adjusted = raw + offset
                        rollover_events += 1
                    else:
                        if event_type == "arrival":
                            bad_arrivals += 1
                        else:
                            bad_departures += 1

                previous_event = adjusted
                previous_raw = raw

    print("Stop-time rows:", len(df))
    print("Missing arrival/departure:", missing_arr, "/", missing_dep)
    print("Invalid arrival/departure formats:", invalid_arr, "/", invalid_dep)
    print("Invalid stop sequences:", invalid_seq)
    print("Duplicate trip/sequence pairs:", duplicate_pairs)
    print("Trips with non-increasing sequences:", decreasing_sequences)
    print("Times >= 24:00 (validity not implied):", over_24_arr, "/", over_24_dep)
    print("Detected midnight rollovers:", rollover_events)
    print("Remaining arrival-order violations:", bad_arrivals)
    print("Remaining departure-order violations:", bad_departures)


def main():
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        if not (folder / "stop_times.txt").exists():
            continue

        print(f"\n--- {folder.name} ---")
        validate(folder)


if __name__ == "__main__":
    main()
