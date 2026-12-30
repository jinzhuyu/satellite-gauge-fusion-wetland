# Literature review: satellite–gauge complementarity and substitution for wetland hydrological monitoring

*Prepared 2026-12-30. Bibliographic data verified against OpenAlex (all DOIs resolved "exact"). Search covered OpenAlex
keyword searches (17 query formulations, ~1,500 candidate titles screened) through December 2026, including preprints
(ESS Open Archive) and EGU abstracts.*

## 0. Depth of examination (read this first)

| Code | Meaning |
|---|---|
| **F** | Full text (or most of it) read by the agent. Only two papers: Jones (2015) and Hartke & Wright (2022), both via a fetched page; parts of each rest on a tool summary of truncated text. |
| **A** | Abstract read (via OpenAlex). |
| **M** | Metadata only (title, venue, author keywords). Content statements beyond those are marked "(to verify)". |

Full texts of Palomino‑Ángel et al. (2024, Wiley) and Alonso et al. (2020, ScienceDirect) could not be retrieved (HTTP 403).
**No claim in this review rests on a full reading of more than two papers.** Before submission, the five closest
competitors (§3) must be read in full; that work is listed in the research assessment.

A limited search that finds no study is not evidence that no study exists. "Not found" below means "not found in this search".

## 1. Research streams and what they establish

**(1) Satellite–gauge integration for wetland water level (Everglades).** The Everglades is a well-studied test bed.
Sentinel‑1 InSAR maps relative water‑level *change* with ~3–4 cm accuracy at ~100 m (Liao et al., 2020; Wdowinski et al., 2021 EGU).
ICESat‑2 laser altimetry gives absolute levels with RMSE ≈ 17 cm, and GEDI ≈ 75 cm (Palomino‑Ángel et al., 2024).
Combining ICESat‑2 with InSAR reaches RMSE 15.4 cm, or 7.8 cm after removing long-wavelength bias (Wdowinski & Palomino‑Ángel, 2025 EGU).
C‑band backscatter responds to water depth, modulated by vegetation (Zhang et al., 2022 RSE; Zhang, Wdowinski & Gann, 2022 RS; John et al., 2016).
All of these studies use EDEN gauges as **reference or calibration data**. None asks how much of a gauge network the satellite could stand in for.

**(2) Inundation, hydroperiod and dry-down from optical data.** MODIS inundation in the Everglades (Ordoyne & Friedl, 2008).
MODIS daily vs. 8‑day composites (Chen et al., 2013). Landsat vs. EDEN depth agreement of about 73 % per scene (Jones, 2015).
Landsat long-term seasonal inundation (Hasan et al., 2023). MODIS + field loggers for high-frequency hydroperiod (Alonso et al., 2020).
The closest recent work is a preprint that predicts **annual hydroperiod at EDEN gauges** from geospatial foundation-model
embeddings plus expert remote-sensing features, using buffered spatial CV (Abrahamson & Stegen, 2026).

**(3) Gauge density and satellite–gauge merging.** This stream is mature for **precipitation**. Examples: blending
satellite precipitation under varying gauge densities for drought monitoring (Bai et al., 2019); density and spatial
distribution effects in merged precipitation (Chen et al., 2020); and the break-even gauge density/distance beyond which
IMERG outperforms interpolated gauges (Hartke & Wright, 2022: below about 2 gauges per 10,000 km², or beyond 80–100 km from
the nearest gauge). These studies supply both the conceptual template and the vocabulary ("break-even density") for our RQ2.
Their quantity, physics and scales (km, rainfall) differ from wetland stage, where gauges are strongly correlated across 10–50 km.

**(4)–(5) Complementarity, substitution and network redesign.** Rain-gauge network design using satellite data
(Huang et al., 2020) shows that satellite fields are used for *where to place* gauges. We found no study that quantified the
**equivalent number of wetland water-level gauges** that satellite observations replace. Nor did we find a comparison of that
equivalence across monitoring objectives.

**(6)–(7) Spatial support and temporal mismatch.** Chen et al. (2013) compare daily with composite MODIS. The user's pilot
shows that matching MODIS on its nominal composite date rather than the actual acquisition date biases matched water levels by
about 4 cm (reproduced here: 4.07 cm on test dates). We found no study that separates the **physical support** (30 m–2 km)
from the **sensor** in wetland stage estimation.

**(8)–(9) Adaptive fusion, residual learning, multi-fidelity.** Common in precipitation merging: two-stage residual and bias
correction, stacking, and time-varying weights (e.g., 2021–2026 merging papers in the search list). In spatial statistics there
is a formal point–grid fusion with change of support (Zheng et al., 2026, INLA‑SPDE; demonstrated on soil moisture with
simulations calibrated to realistic sensor densities). Gauge-only ML water-level models for the Everglades are strong
(Petkewich & Conrads, 2013: 72 % of 667 EDEN gap-filling regressions have R² > 0.90; Bassah et al., 2025 ConvLSTM;
Forde et al., 2023). Any satellite "benefit" therefore has to be shown against a strong gauge-only benchmark.

**(10) Event-level, management-relevant evaluation.** Hydroperiod and binary inundation agreement are common
(Jones, 2015; Abrahamson & Stegen, 2026). Detection of significant water-depth increase is assessed with overall accuracy
(Zhang et al., 2022 RS). We found no study that evaluates low-water occurrence, persistent low-water events and hydroperiod
side by side **as a function of gauge density**.

## 2. Literature comparison table

| # | Citation (DOI/URL) | Depth | Research objective | Study area | Ground obs. | Satellite | Fusion method | Gauge-density analysis | Network substitution | Event-level eval. | Main findings | Overlap with our study | Remaining opportunity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Ordoyne & Friedl 2008, RSE, https://doi.org/10.1016/j.rse.2007.08.027 | M | Characterise seasonal inundation with MODIS | Everglades | Water level / depth (keywords) | MODIS (+LST, tree cover keywords) | Not established (to verify) | Not found | No | Inundation (to verify) | – | Same region, MODIS | Gauge-conditional value not addressed |
| 2 | Chen et al. 2013, Wetlands, https://doi.org/10.1007/s13157-013-0439-4 | M | Compare MODIS daily vs 8‑day composites for inundation | Murray–Darling floodplains | Landsat reference (keywords) | MODIS daily/8‑day, Landsat TM | Index thresholding (mNDWI keyword) | No | No | Inundation extent | – | Composite timing issue | Stage, gauges not involved |
| 3 | Jones 2015, Remote Sens., https://doi.org/10.3390/rs70912503 | F | Evaluate training-free Landsat water detection vs EDEN | WCA1–3, ENP, BCNP; 2000–2011 | 312 EDEN gauges sampled; 175 with ground elevation | Landsat 5 TM SR (~30 m) | Static MNDWI rules; agreement analysis | No | No | Binary inundated/dry agreement | Mean scene agreement 0.73; omission dominates; vegetation lowers agreement | EDEN depth as truth | No gauge-conditional analysis; no stage |
| 4 | Bai, Wu & Wang 2019, J. Hydrol., https://doi.org/10.1016/j.jhydrol.2019.124007 | M | Blend PERSIANN‑CDR with gauges for drought monitoring under varying gauge density | China | Rain gauges | PERSIANN‑CDR | Blending | **Yes** | Implicit | Drought indices (SPI, scPDSI) | – | Density-dependent merging template | Precipitation, not wetland stage |
| 5 | Alonso, Muñoz‑Carpena & Kaplan 2020, RSE, https://doi.org/10.1016/j.rse.2020.111807 | M | Reconstruct historical hydroperiod at high temporal frequency by coupling field monitoring and MODIS | Palo Verde NP, Costa Rica (keywords) | High-resolution field water-level monitoring | MODIS | Supervised classification coupled with water level (keywords) | Not found | No | Hydroperiod | – | Gauge + MODIS coupling for hydroperiod | Single wetland; density/substitution not addressed (to verify) |
| 6 | Liao, Wdowinski & Li 2020, RSE, https://doi.org/10.1016/j.rse.2020.112051 | M | Regional-scale water-level change from S1 InSAR | Everglades | EDEN gauges (validation) | Sentinel‑1 InSAR | InSAR processing, tropospheric correction | No | No | No | ~cm-level relative change (EGU 2021: 3–4 cm at 100 m) | Same region; independent sensor | Relative changes only; gauges calibrate |
| 7 | Palomino‑Ángel, Wdowinski & Li 2024, WRR, https://doi.org/10.1029/2023WR035422 | A | Evaluate ICESat‑2 / GEDI water level & depth | Everglades, 2020–2021 | Gauge-based level & depth | ICESat‑2 ATL08, GEDI L2A | Accuracy assessment; LAI correction | No | No | No | RMSE 0.17 m (ICESat‑2) / 0.75 m (GEDI) | Same region | Sparse tracks; no gauge-conditional value |
| 8 | Zheng et al. 2026, Spatial Statistics, https://doi.org/10.1016/j.spasta.2026.100998 | A | Point–grid fusion with change of support and misaligned covariates | Elliot Water catchment, Scotland (soil moisture) | In-situ sensors | Satellite soil moisture + DEM | Bayesian INLA‑SPDE | **Simulated** sensor availability | No | No | Fusion beats single-source; stability vs number of points | Formal change-of-support fusion | Soil moisture; simulation-based density analysis |
| 9 | Abrahamson & Stegen 2026, ESS Open Archive (preprint), https://doi.org/10.22541/essoar.15014135/v1 | A | Predict annual hydroperiod at EDEN gauges from GFM embeddings & expert features | Everglades | EDEN gauges (+EDEN surfaces) | AlphaEarth/TESSERA/OlmoEarth embeddings; Landsat DSWE | Ridge/RF/XGBoost; buffered spatial & leave-one-year-out CV | No | No | Annual hydroperiod (% inundated) | Spatial MAE 11.2 pp (TESSERA) vs 27.2 (DSWE) | **Closest competitor**: EDEN + satellites + spatial CV | Annual, not daily; no gauge-conditional or density/substitution analysis |
| 10 | Hartke & Wright 2022, Remote Sens., https://doi.org/10.3390/rs14215563 | F | Gauge density/distance at which IMERG matches interpolated gauges | CONUS, Brazil; 2015–2018 | Daily rain gauges (SCDNA, CEMADEN) | IMERG Early/Late | IDW vs satellite, Monte Carlo subsampling | **Yes** | **Break-even density** | POD/POFA | IMERG comparable below ~2 gauges/10⁴ km² or >80–100 km | Conceptual template for RQ2 | Comparison only (no fusion); precipitation |
| 11 | Chen et al. 2020, IEEE TGRS, https://doi.org/10.1109/tgrs.2020.3037099 | A | Effect of gauge density & distribution on merged precipitation | Two Chinese provinces | Dense rain gauges | TMPA, IMERG | Two-stage downscaling–integration | **Yes** | No | No | Influence decreases with density; sparse networks benefit most | Density-dependent fusion benefit | Precipitation |
| 12 | Huang et al. 2020, Remote Sens., https://doi.org/10.3390/rs12010194 | A | Optimise rain-gauge network design using satellite data | Upper Chaobai River | Rain gauges | Satellite precipitation | Greedy ranking (information index) | Network design | Placement, not substitution | No | Better layout & accuracy | Network design with satellites | Precipitation; no substitution metric |
| 13 | Zhang et al. 2022, RSE, https://doi.org/10.1016/j.rse.2021.112864 | M | S1 backscatter variation vs water depth & vegetation | Everglades | Water depth (EDEN) | Sentinel‑1 VV/VH | Statistical analysis | No | No | No | Depth and vegetation jointly control backscatter (keywords) | S1 features at EDEN | No gauge-conditional prediction |
| 14 | Zhang, Wdowinski & Gann 2022, Remote Sens., https://doi.org/10.3390/rs14061415 | A | Detect significant water-depth increase (Irma) from S1 | Everglades | Pre-event depth baseline | Sentinel‑1 (20 m → 400 m) | NDBI thresholding | No | No | **Yes** (SWDI detection, OA 81 %) | Detects rapid rises | Event-type objective | Single event; not gauge-density |
| 15 | John, Fuentes & Gann 2016, EWRI, https://doi.org/10.1061/9780784479841.006 | A | RADARSAT‑2 + WorldView‑2 NDVI vs water stage | Everglades | EDEN gauges | RADARSAT‑2, WV‑2 | Linear regression by vegetation class | No | No | No | Additive depth + NDVI models R² 0.62–0.92 | Vegetation-dependent satellite–stage link | Commercial data; small sample |
| 16 | Petkewich & Conrads 2013, USGS OFR, https://doi.org/10.3133/ofr20131251 | A | Regression equations to fill missing EDEN gauge data | EDEN network | 223 stations | None | Linear regression on 3 neighbour gauges | Implicit | No | No | 72 % of equations R² > 0.90 | Gauge-only Scenario A benchmark | Shows a strong gauge baseline exists |
| 17 | Hasan, Liu & Xu 2023, Geographies, https://doi.org/10.3390/geographies3010010 | A | Seasonal inundation dynamics 2002–2021 | Everglades | – | Landsat (GEE) | Automated thresholding; trend tests | No | No | Seasonal inundation | Wet/dry season differences; coastal permanence | Optical inundation | No gauges |
| 18 | Bassah et al. 2025, J. Hydrol., https://doi.org/10.1016/j.jhydrol.2024.132195 | A | Regional water-level forecasting with ConvLSTM | Everglades (~9,138 km²) | EDEN 2002–2023 | None | ConvLSTM vs local ANN | No | No | No | MARE 0.38–1.4 % (2-day lead) | Gauge-only ML benchmark | No satellite |
| 19 | Forde et al. 2023, book chapter, https://doi.org/10.1002/9781119639268.ch7 | A | ML water-level forecasting complementing numerical model | Southern Everglades | 5 stations | None | TDNN, LSTM | No | No | No | ML improves 24 h forecasts | Gauge-only ML | No satellite |
| 20 | Wdowinski & Palomino‑Ángel 2025, EGU, https://doi.org/10.5194/egusphere-egu25-11865 | A | ICESat‑2 + S1 InSAR absolute water-level change maps | Everglades 2018–2023 | Gauges (validation, EDEN) | ICESat‑2, S1 InSAR | Altimetry calibrates InSAR | No | No | No | RMSE 15.4 cm → 7.8 cm after de-biasing | Multi-sensor satellite stage | Satellite-only; gauges validate |
| 21 | Wdowinski, Liao & Zhang 2021, EGU, https://doi.org/10.5194/egusphere-egu21-6768 | A | Multi-sensor wetland water-level system (plans Louisiana tests) | Everglades (+Louisiana planned) | Ground-based | SAR, InSAR, altimetry, SWOT | System design | No | No | No | InSAR 3–4 cm at 100 m | Mentions Louisiana transfer | Not peer-reviewed |
| 22 | Ghag et al. 2019, EGU, (ADS abstract 2019EGUGA..2115313G) | M | ANN estimation of Everglades water levels | Everglades | Gauges | – | ANN | No | No | No | – | Gauge-only ML | – |

## 3. The five closest competitors (in more depth)

1. **Abrahamson & Stegen (2026, preprint)**: EDEN gauges as targets, satellite-derived predictors, spatially buffered and
   temporal CV, objective = annual hydroperiod. *Uses actual satellite data.* It does **not** condition on existing gauges
   (satellites act as stand-alone predictors), does not vary the gauge network, and evaluates annual rather than daily or
   event outcomes. Main risk to our novelty: it occupies "EDEN + satellites + ML + hydroperiod". Our differentiation must be
   the *gauge-conditional* (incremental) question and the substitution metric.
2. **Hartke & Wright (2022)**: the methodological template for "where can satellites replace interpolated gauges"
   (break-even density and distance). Uses actual data. Precipitation only, and comparison only (no fusion). Our study
   transfers the idea to wetland stage, adds fusion, and asks whether the break-even point depends on the monitoring objective.
3. **Jones (2015)**: the same EDEN depth-based ground truth with actual Landsat data. Binary agreement only; no
   gauge-conditional analysis. Provides prior evidence that vegetation (NDVI) controls satellite–gauge agreement.
4. **Alonso et al. (2020)**: couples field water-level monitoring with MODIS to reconstruct hydroperiod (a gauge–satellite
   complement). It concerns a single wetland and, judging from title and keywords, does not examine network density
   (to verify from full text).
5. **Zheng et al. (2026)** and **Chen et al. (2020)** / **Bai et al. (2019)**: methodological competitors for change-of-support
   fusion and density effects. Zheng's density analysis is **simulation-based**. Chen and Bai concern precipitation.

Sentinel‑1 InSAR and altimetry studies (Liao 2020; Palomino‑Ángel 2024; Wdowinski 2025) are **complementary sensing**
literature rather than competitors. They estimate stage from satellites and use gauges only for validation or calibration.

## 4. Answers to the specific questions

- *Simulated vs actual observations*: all listed wetland studies use actual satellite data. Of the density studies, Zheng et al.
  (2026) simulate sensor availability; Hartke & Wright (2022), Chen et al. (2020) and Bai et al. (2019) subsample real gauges.
- *Explicit "number of stations compensated" for wetland stage*: **not found**. Hartke & Wright give an analogous break-even
  density for precipitation.
- *Substitution compared across monitoring objectives*: **not found** for wetlands.
- *Adaptive fusion under changing gauge availability*: time-varying and error-aware weighting exists in precipitation merging.
  For wetland stage, **not found**.
- *Is the practical gap already substantially addressed?* **No, but it is narrower than the original framing suggests.** The
  satellite–EDEN link (stage, depth, inundation, hydroperiod) is well studied, and a 2026 preprint already does EDEN-wide
  hydroperiod prediction with satellite features and spatial CV. The defensible gap is the **gauge-conditional** question:
  incremental satellite value given an existing network of a given density, the equivalent-gauge (substitution) metric, and
  its dependence on the monitoring objective. That gap has template studies in precipitation but, in this search, none for
  wetland stage.

## 5. Implication for the research questions

The literature supports keeping the practical objective. RQ1 should be framed as *incremental* (residual) information
relative to strong gauge-only models, not as "satellites estimate stage". RQ2 should use the break-even/equivalent-gauge
language of the precipitation literature, which gives reviewers a familiar frame. A sophisticated adaptive model (RQ3)
should be justified only by demonstrated, predictable heterogeneity (see `preliminary_results.md`).
