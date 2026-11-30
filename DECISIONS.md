# Decisions

> **Please edit this in your own voice before submitting.** The assignment explicitly asks for your own words and says you may be asked to explain these choices.

## 1. The visit

I would send the volunteer to **S08 (Plains Grange Hall)**. I would first check whether the modem/SIM is registered and whether the logger is still saving measurements locally. The weather file has a gap from 16 March 14:00 to 18 March 01:30, and the maintenance note says the website stopped showing data before the SIM was topped up. The GPS file also has fewer hourly records than the other stations. I would then compare the logger clock, local stored files and upload timestamps, and finish by making a test upload.

S06 is my second choice. It has 36 conflicting duplicate timestamps around the battery replacement on 24 March and is missing the final six hours of the pack. I chose S08 because its evidence points to a specific communications problem that a technician can test and potentially fix in one hour. S06 needs more investigation into which conflicting records are authoritative.

## 2. My least certain call

My least certain decision is to **keep S07 wind-speed data but flag it for review**. After the anemometer replacement on 26 March, S07's daily mean wind speed drops to roughly 1–4 km/h, while the other stations generally remain much higher. This suggests a station-specific change. However, the weather data are reanalysis-derived, and the maintenance notes/hardware are fictional; a real change in local conditions or a data-generation artefact cannot be ruled out. The single most useful evidence would be the original raw logger output plus the replacement instrument's calibration/installation record for the days before and after 26 March.

## 3. Where the AI was wrong

One code suggestion used `station_info["latitude"]` and `station_info["longitude"]`. It failed with a `KeyError` because the actual `stations.csv` columns are named `lat` and `lon`. I checked the real column list and corrected the code rather than assuming the suggested names were present.

A second risk was treating a maintenance note as proof of a failed sensor. I checked the measurements around the logged maintenance time and compared stations before deciding whether to exclude data. For example, S02 pressure changes gradually around the board replacement, so I did not automatically discard all post-replacement pressure readings.

## 4. Next year: 500 stations

I would keep automated checks for schema errors, missing timestamps, duplicates, impossible values, clock drift and abrupt statistical changes. Every flag should include a severity, evidence, affected channel and a reproducible rule. I would group repeated alerts into incidents and rank them so people see the most important problems first.

I would drop noisy one-off warnings that do not affect a decision, and I would not send a technician based only on an automated anomaly score. I would refuse to automatically invent missing weather values, choose between conflicting duplicate records, or declare a sensor faulty without independent evidence. Those cases should be marked for review with the original data preserved.

## 5. By hand: S04 solar noon on 20 March 2025

S04 is at longitude 105.146° W. Earth turns 15° per hour, so the longitude correction is:

105.146 ÷ 15 = 7.01 hours.

S04 is at longitude 105.146° W. Earth rotates 15° per hour, so the longitude correction is:

105.146 ÷ 15 = 7.01 hours, or approximately 7 hours and 1 minute.

Ignoring the equation of time, solar noon would be approximately 12:00 + 7:01 = 19:01 UTC. Around 20 March, the equation of time adds approximately 7 minutes, giving an estimated solar noon of 19:08 UTC.

This estimate is useful for checking whether the global horizontal irradiance (ghi_wm2) curve peaks around the expected solar-noon period. It is a rough validation check, not a precise astronomical calculation.