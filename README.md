Full name: MAZIN ANSARI
Email: ansari.mazin@mitwpu.edu.in  
Video: https://drive.google.com/file/d/1S2X5M1nqKqLcjIYIWMSPm8reUg3Diznc/view?usp=drivesdk
Run: `python checker.py ridgeline_data_pack`

# Aeron Systems — Weather Data Quality Review

## Files
- `checker.py`: Reads a data-pack folder and generates `flags.csv` in the current directory.
- `flags.csv`: Contains the identified data-quality issues and recommended actions.
- `report.html`: Printable network-health summary.
- `DECISIONS.md`: Explains the main decisions and reasoning.

## How to Run

Install the required dependency:

```bash
python -m pip install pandas
```

Run the checker from the repository root:

```bash
python checker.py ridgeline_data_pack
```

The folder passed to the script must contain `stations.csv` and a `data/` directory. The data pack is not included in this repository and must not be committed or shared.

## Checks Implemented
- Required station files and weather-data columns.
- Missing timestamps based on the expected logging interval.
- Duplicate timestamps, including identical and conflicting records.
- Relative humidity readings above 100%.
- Isolated temperature spikes compared with neighbouring readings.
- Unusual daily wind-speed changes compared with other stations.

The checker assigns an action to each finding: `exclude`, `correct`, or `keep`.

## Known Limitations
The checker is intentionally conservative. It does not fill missing values, automatically choose between conflicting duplicate records, or declare hardware failure. The S07 wind-speed change is flagged for review, not automatically excluded.

GPS sentence validation and automated solar-position checks are not implemented.

## Important Note
The supplied pack README states that weather values are based on ERA5/reanalysis data and that station hardware and maintenance notes are fictional. Therefore, findings should be treated as data-quality observations, not proof of physical equipment failure.
