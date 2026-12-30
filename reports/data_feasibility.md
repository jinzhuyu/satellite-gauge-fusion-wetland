# Data feasibility: EDEN ground monitoring and actual satellite observations (2010–2025)

Status: complete for EDEN, MODIS, Sentinel-2 and Sentinel-1. Landsat/HLS was checked for access only. CRMS was not attempted.
Every number below comes from files in `data/` and `results/` and from scripts in `src/`. No synthetic or simulated observations are used.

## 1. Ground data (EDEN / USGS)

| Item | Result |
|---|---|
| Source | USGS EDEN EVE service (`sofia.usgs.gov/eden/eve`): daily median water level, ft NAVD88, with data-type (O/E/H/D/M) and quality (F/P/R) flags. Station pages give agency, coordinates, vegetation and surveyed ground elevation. The USGS Water Data OGC API was used for the inventory cross-check (251 series; 107 with stage covering 2017–2023, many in canals). |
| Stations downloaded | 314 listed; 306 with data; 1,788,264 station-days (2010–2025). WCA2U1 and WCA2U3 returned no data. |
| Agencies | USGS 128, SFWMD 125, ENP 59 |
| Datum | 310 of 314 stations report NAVD88 natively (4 unknown, all excluded). EDEN gives the NGVD29→NAVD88 shift per station. No mixed-datum series were found. |
| Station types | 181 marsh, 98 canal/structure, 28 coastal, 7 other. Only marsh gauges are used as targets or references. |
| Ground elevation | 164 of 181 marsh stations (median 6 survey points per station). 37 of the 41 evaluation stations have it, so depth, dry/inundated status and hydroperiod can be computed. |

**Quality control** (`src/quality_control.py`):
- Targets are measured values only: type O (observed) or D (dry, below land surface).
- Estimated (E), hindcast (H) and missing (M) values, and EDEN interpolated surfaces, are **never** used as targets.
- Implausible values are flagged: WL outside −10…25 ft, or a daily change over 1.5 ft.
- Flat-lining is tracked as the longest constant run.

Type-D values were checked and are **real below-ground measurements**, not placeholders: depth median −27 cm (1–99 %: −143 to −1 cm), with 115 unique values per station on average.

**Inclusion** for the Sentinel era:
- marsh station;
- at least 70 % measured days in both 2017–2021 and 2022–2025;
- no more than 5 implausible values.

This leaves **125 stations**: ENP 60, WCA3A 19, BCNP 18, WCA2 8, WCA3B 8, WCA1 6, Pennsuco 6. Of the 181 marsh stations, 30 fail coverage and 22 fail plausibility (some fail both).

Among the 125 included stations:
- median measured coverage is 99.6 % (2017–2021) and 98.6 % (2022–2025);
- median share of estimated days is 1.5 % (max 19.7 %);
- in the Sentinel era 97.0 % of station-days are target-eligible;
- quality flags: 64 % final, 22 % provisional, 14 % real-time.

Provisional and real-time values are used as targets and are a stated limitation.

Network geometry: the median nearest-neighbour distance among the 125 stations is 4.4 km (max 15.8 km).

**Pilot check.** The 11 EDEN_4–14 gauges over 2010–2024 have 5,479 dates with any observation (reference 5,456) and 4,287 complete dates (reference 3,871). The difference is consistent with counting O+D rather than O only.

**Known QC gap.** BCA18 (Big Cypress) has a 2023–2024 record that is 80–90 % type D and provisional. It sits about 40 cm below its own 2010–2022 range, while neighbouring gauges were wet. This is probably a sensor or datum problem, and the automatic QC did not catch it. The primary analysis keeps BCA18 as pre-specified. A post-hoc sensitivity analysis excludes it; the conclusions do not change (`results/tables/sensitivity_exclude_BCA18.csv`).

## 2. Satellite data actually acquired

All satellite data came from the Microsoft Planetary Computer STAC with anonymous signed URLs. No accounts or paid services were used.

| Product | Collection | Items processed | Stations | Valid obs / station (2017–2025, median) | Revisit gap median / P90 (d) |
|---|---|---|---|---|---|
| MODIS Terra MOD13Q1 v061 | modis-13Q1-061 (h10v06) | 724 composites, Terra + Aqua, 2010–2025 | 181 marsh | 191 | 16 / 27 |
| MODIS Aqua MYD13Q1 v061 | same | (included above) | 181 | 176 | 17 / 30 |
| Sentinel-2 L2A | sentinel-2-l2a | 4,455 scenes (6 MGRS tiles, cloud < 50 %, reprocessing duplicates removed) | 41 evaluation | 236 (valid ≥ 50 % within 500 m) | 7 / 25 |
| Sentinel-1 RTC | sentinel-1-rtc | 528 of 530 scenes (2 VV-only scenes skipped) | 41 evaluation (125 partial) | 247 | 12 / 24 |
| Landsat C2 L2, HLS S30/L30 | landsat-c2-l2, hls2-* | access verified only | — | — | — |

Processing details:
- **MODIS:** red, NIR, MIR, blue, NDVI and NMI over 1×1, 3×3, 5×5 and 9×9 pixel windows. The pixel reliability flag must be 0 or 1. The **actual acquisition date** comes from the per-pixel composite day-of-year. Acquisition falls a mean of 7.5 days (max 20) after the composite start. Matching water level to the nominal rather than the actual date changes it by 4.07 cm on pilot test dates (the user's reference value is 4.05).
- **Sentinel-2:**
  - Reads use the 1024² cloud-optimised tiles.
  - The processing-baseline-4 offset of −1000 DN is applied, and only SCL classes 4–7 count as valid.
  - Indices: NDVI, NDWI, MNDWI and NDMI over 10 m, 30 m, 100 m, 250 m, 500 m and 1 km windows. Spread at 500 m and 1 km, plus the open-water fraction within 1 km.
  - A small number of ratio values were ±inf from zero denominators; they were set to NaN and indices were clipped to [−1, 1].
  - The share of scenes with at least 50 % valid pixels within 500 m varies by month: 0.71 in January, 0.52–0.57 in June–November (wet-season cloud).
- **Sentinel-1:** VV and VH gamma0 averaged in linear power, then converted to dB. VH/VV ratio over the same window sizes. 96 % of scenes are ascending (510 of 530), and Sentinel-1B scenes are rare in this collection. About 25–30 valid scenes per year per station. One evaluation station is near the swath edge and has only 21 scenes.

**Operational ages** (latest valid observation before each date, never later), from the `oper` predictions:
- Sentinel-2: 0–10 days, typically 2–5.
- Sentinel-1: 0–12 days, roughly uniform.
- MODIS: 0–16 days by actual acquisition date.

With the full pool, at least one product is available within its age limit on about 99 % of test station-days: a median of 1,069 of 1,076 test days per station have satellite data.

## 3. Deviations from the plan (all logged in `experimental_protocol.md`, made before any Sentinel comparison was run)

1. Sentinel-2 extraction was restricted to the 41 evaluation stations. Reference gauges carry no satellite features in the design.
2. Scene cloud cover was limited to < 50 %.
3. The largest window was cut from 2 km to 1 km, and band B12 was dropped.
4. The split is 41 evaluation stations and an 84-station pool (planned 40/85).

These were made because Sentinel-2 reads ran at about 6–12 scenes per minute. With 48 parallel workers this rose to about 45–57 per minute.

Partway through, cached scene links carried expired access tokens and about 2,500 Sentinel-2 and 370 Sentinel-1 scenes failed (HTTP 403). `resign()` in `src/download_satellite.py` now strips the old token before re-signing. Every failed scene was then re-extracted except the two Sentinel-1 scenes that lack VH.

## 4. Feasibility verdict

- **Ground data: strong.** The network is dense: 125 well-maintained marsh gauges, median nearest-neighbour distance 4.4 km. It has a common datum, explicit measured/estimated flags and surveyed ground elevation. This is ideal for testing *incremental* satellite value. It is also exactly the setting where gauge-only models are hard to beat, which drives the results.
- **Satellite data: adequate in quantity, weak in physical sensitivity.** There are about 26 Sentinel-2 and 27 Sentinel-1 valid scenes per station per year. However, the marsh is mostly emergent sawgrass and wet prairie: the median NDWI within 500 m is −0.50 and the 1 km open-water fraction is 0 at more than 75 % of observations. Optical indices therefore track vegetation more than water level (Fig. 1, right panel), and C-band backscatter saturates under dense emergent vegetation.
- **Not done:** CRMS (optional) and Landsat/HLS features. Both are straightforward extensions with the existing code, since the STAC access pattern is identical.
