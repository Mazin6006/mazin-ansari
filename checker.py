
import argparse
from pathlib import Path

import pandas as pd


TIME = "timestamp_utc"

CHANNELS = [
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]

COLUMNS = [
    "station_id",
    "channel",
    "start_utc",
    "end_utc",
    "issue",
    "action",
    "note",
]


def add(flags, station, channel, start, end, issue, action, note):
    """Add one problem to the output list."""
    flags.append({
        "station_id": station,
        "channel": channel,
        "start_utc": pd.Timestamp(start).strftime("%Y-%m-%d %H:%M"),
        "end_utc": pd.Timestamp(end).strftime("%Y-%m-%d %H:%M"),
        "issue": issue,
        "action": action,
        "note": note,
    })


def runs(timestamps, step):
    """Group consecutive timestamps into continuous intervals."""
    timestamps = sorted(pd.Timestamp(t) for t in timestamps)

    if not timestamps:
        return []

    result = []
    start = previous = timestamps[0]

    for ts in timestamps[1:]:
        if ts - previous == step:
            previous = ts
        else:
            result.append((start, previous))
            start = previous = ts

    result.append((start, previous))
    return result


def load_data(folder):
    """Load station information and weather data."""
    folder = Path(folder)

    station_file = folder / "stations.csv"
    data_folder = folder / "data"

    if not station_file.exists():
        raise FileNotFoundError("stations.csv was not found.")

    if not data_folder.exists():
        raise FileNotFoundError("The data folder was not found.")

    stations = pd.read_csv(station_file)
    frames = {}

    for file in sorted(data_folder.glob("S*.csv")):
        sid = file.stem

        df = pd.read_csv(file)
        if TIME not in df.columns:
            raise ValueError(f"{file.name} is missing {TIME}")

        df[TIME] = pd.to_datetime(
            df[TIME], errors="coerce"
        )

        df = df.dropna(subset=[TIME]).sort_values(TIME)

        for col in CHANNELS:
            if col in df.columns:
                df[col] = pd.to_numeric(
                    df[col], errors="coerce"
                )

        frames[sid] = df

    if not frames:
        raise ValueError("No station CSV files were found.")

    return stations, frames


def check_dataset(folder):
    """Run data-quality checks and return all flags."""
    stations, frames = load_data(folder)

    flags = []

    # Use the overall dataset date range to identify
    # missing timestamps, including missing records at the end.
    all_times = pd.concat(
        [df[TIME] for df in frames.values()],
        ignore_index=True
    )

    global_start = all_times.min().floor("10min")
    global_end = all_times.max().ceil("10min")

    for sid, df in frames.items():

        station_info = stations[
            stations["station_id"] == sid
        ]

        if len(station_info):
            interval = int(
                station_info.iloc[0].get(
                    "logger_interval_min", 10
                )
            )
        else:
            interval = 10

        step = pd.Timedelta(minutes=interval)

        expected = pd.date_range(
            global_start,
            global_end,
            freq=step
        )

        actual = df[TIME].drop_duplicates().sort_values()

        # 1. Missing timestamps
        missing = expected.difference(actual)

        for start, end in runs(missing, step):
            add(
                flags,
                sid,
                "all",
                start,
                end,
                "Missing timestamp interval",
                "exclude",
                "Expected records are absent. Do not interpolate "
                "without source evidence."
            )

        # 2. Duplicate timestamps
        duplicate_rows = df[
            df.duplicated(TIME, keep=False)
        ]

        exact_duplicate_times = []
        conflict_times = {}

        for timestamp, group in duplicate_rows.groupby(TIME):

            # Check whether all copies are identical.
            if len(group.drop_duplicates()) == 1:
                exact_duplicate_times.append(timestamp)
                continue

            # Identify which measurement channels conflict.
            for col in CHANNELS:
                if col not in group.columns:
                    continue

                if group[col].nunique(dropna=False) > 1:
                    conflict_times.setdefault(
                        col, []
                    ).append(timestamp)

        # Exact duplicate records: retain one copy.
        for start, end in runs(
            exact_duplicate_times, step
        ):
            add(
                flags,
                sid,
                "all",
                start,
                end,
                "Exact duplicate records",
                "correct",
                "Identical rows share these timestamps. "
                "Retain one copy per timestamp."
            )

        # Conflicting duplicate measurements.
        for col, timestamps in conflict_times.items():
            for start, end in runs(timestamps, step):
                add(
                    flags,
                    sid,
                    col,
                    start,
                    end,
                    "Conflicting duplicate timestamps",
                    "exclude",
                    f"Multiple different {col} values occur "
                    "at these timestamps. Source ordering "
                    "is insufficient to choose one."
                )

        # 3. Relative humidity above 100%.
        # Group nearby abnormal readings separated by
        # no more than 30 minutes to avoid excessive flags.
        if "rh_pct" in df.columns:

            rh = (
                df.drop_duplicates(TIME)
                .set_index(TIME)["rh_pct"]
                .sort_index()
            )

            bad_times = list(rh.index[rh > 100])

            if bad_times:
                groups = []
                start = previous = bad_times[0]

                for ts in bad_times[1:]:

                    if ts - previous <= pd.Timedelta(minutes=30):
                        previous = ts
                    else:
                        groups.append((start, previous))
                        start = previous = ts

                groups.append((start, previous))

                for start, end in groups:
                    add(
                        flags,
                        sid,
                        "rh_pct",
                        start,
                        end,
                        "Relative humidity above 100%",
                        "exclude",
                        "Values above 100% are physically "
                        "invalid under the normal RH definition. "
                        "Nearby abnormal readings are grouped "
                        "into one interval."
                    )

        # 4. Isolated temperature spikes.
        if "temp_c" in df.columns and len(df) >= 3:

            clean = (
                df.drop_duplicates(TIME, keep=False)
                .set_index(TIME)
                .sort_index()
            )

            temperature = pd.to_numeric(
                clean["temp_c"], errors="coerce"
            )

            previous = temperature.shift(1)
            following = temperature.shift(-1)

            spike = (
                (temperature - previous).abs().gt(25)
                & (temperature - following).abs().gt(25)
                & (previous - following).abs().lt(5)
            )

            for timestamp in temperature.index[
                spike.fillna(False)
            ]:
                add(
                    flags,
                    sid,
                    "temp_c",
                    timestamp,
                    timestamp,
                    "Isolated temperature spike",
                    "exclude",
                    "This reading differs by more than "
                    "25 C from both immediate neighbours, "
                    "while the neighbours agree within 5 C."
                )

    # 5. Cross-station wind-speed comparison.
    # Keep suspicious values for review rather than
    # automatically excluding them.
    daily = {}

    for sid, df in frames.items():

        if "wind_kmh" not in df.columns:
            continue

        clean = df.drop_duplicates(TIME).copy()
        clean["day"] = clean[TIME].dt.floor("D")

        daily[sid] = clean.groupby("day")[
            "wind_kmh"
        ].mean()

    if len(daily) >= 3:

        wind = pd.DataFrame(daily).sort_index()

        for sid in wind.columns:

            peers = wind.drop(columns=[sid])
            peer_median = peers.median(axis=1)

            ratio = (
                wind[sid]
                / peer_median.replace(0, pd.NA)
            )

            suspicious_days = ratio[
                (ratio < 0.5)
                & wind[sid].notna()
                & peer_median.notna()
            ].index

            for start, end in runs(
                suspicious_days, pd.Timedelta(days=1)
            ):

                # At least three consecutive suspicious days.
                if (end - start).days >= 2:

                    add(
                        flags,
                        sid,
                        "wind_kmh",
                        start,
                        end + pd.Timedelta(
                            hours=23, minutes=50
                        ),
                        "Station-specific wind-speed drop",
                        "keep",
                        "Daily wind mean is less than half "
                        "the peer-station median for at least "
                        "three consecutive days. Retain "
                        "provisionally and review."
                    )

    result = pd.DataFrame(flags, columns=COLUMNS)

    if not result.empty:
        result = result.sort_values(
            ["station_id", "start_utc", "channel"]
        )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Weather station data-quality checker"
    )

    parser.add_argument(
        "data_folder",
        help="Path to the weather data-pack folder"
    )

    args = parser.parse_args()

    flags = check_dataset(args.data_folder)

    output_file = Path.cwd() / "flags.csv"

    flags.to_csv(output_file, index=False)

    print(f"\nChecker completed successfully.")
    print(f"Total flags generated: {len(flags)}")
    print(f"Output saved to: {output_file}")

    if not flags.empty:
        print("\nFlags by station:")
        print(
            flags["station_id"]
            .value_counts()
            .sort_index()
            .to_string()
        )


if __name__ == "__main__":
    main()
