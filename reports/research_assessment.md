# Research assessment and recommendation

Basis: E1–E5 executed on actual data (see `preliminary_results.md` and `data_feasibility.md`), plus the literature review (`literature_review.md`). Written 2026-12-30.

## 1. Recommendation: **PIVOT** (reframe; do not abandon)

The original premise does not hold in the Everglades: that satellite observations can *substitute* for ground gauges to a useful degree. In a dense, well-maintained network:
- satellite data did not replace even one gauge: 47 of 48 non-inferiority tests fail, including "0 gauges + satellite" vs "1 gauge";
- satellite residual correction worsens accuracy once there are about 10 or more reference gauges;
- real and placebo satellite features are indistinguishable from N = 1 upward.

The work also produced a clean, defensible and apparently novel **boundary result**, worth publishing:
- satellite information is real and detectable only when gauges are absent or very sparse: Sentinel-1 > MODIS > Sentinel-2;
- the benefit crosses zero at about **3–5 gauges per ~10,700 km²**, where the median distance to the nearest gauge is about 19–26 km;
- the crossover is about the same for continuous (MAE) and event (P20, persistent-event, dry/inundated, hydroperiod) objectives;
- satellite features cannot supply a gauge's local offset, which is the dominant source of ungauged-site error (Scenario B: ~20 cm bias vs ~4 cm dynamics error).

The pivot reframes the paper from "when can satellites substitute?" to "**the break-even density for satellite value in wetland stage monitoring, and why it is so low**". It also points the follow-up toward sensors that actually observe water level under vegetation (L-band InSAR, SWOT) and sparse-network wetlands (CRMS, other regions).

Why not the other options:
- **Not GO / CONDITIONAL GO as originally framed:** the headline substitution numbers are zero or negative. A paper sold on substitution would be oversold.
- **Not NO-GO:** the negative result is robust across 149 configurations, three sensors, both operational and matched modes, both pooled and station-median metrics, and the BCA18 exclusion. It answers a question practitioners ask, and the literature has no wetland analogue of the precipitation break-even studies.

## 2. Suitable journals (ranked for the pivoted framing)

1. **Water Resources Research**: welcomes rigorous negative or boundary results and the break-even/network-design framing, with direct links to Hartke & Wright-type work. Best fit.
2. **Hydrology and Earth System Sciences**: open access; values reproducibility and data–model diagnostics.
3. **Journal of Hydrology**: a broad audience for monitoring-network design.
4. **Environmental Research Letters**: a short-format option if condensed to the break-even message.
5. **Remote Sensing of Environment**: only after adding a sensor that responds to water under vegetation (L-band InSAR, SWOT); the current optical and C-band results alone are not novel there.
6. *Wetlands* or *Ecological Indicators*: management audience, with lower methodological expectations.

## 3. Refined title

"How few gauges are enough before satellites stop helping? Break-even network density for satellite-assisted wetland water-level monitoring in the Everglades"

(Alternative: "Satellite observations complement but do not substitute for ground gauges in a dense wetland monitoring network")

## 4. Refined research questions

- **RQ1 (incremental information).** Given an existing gauge network, do Sentinel-1, Sentinel-2 and MODIS observations explain gauge-only prediction errors at unobserved marsh locations beyond a seasonally matched placebo? *Answer so far:* only when there are no gauges.
- **RQ2 (break-even density).** At what network density and distance to the nearest gauge does satellite assistance stop improving accuracy, and does this differ between continuous and event objectives? *Answer so far:* N ≈ 3–5 per ~10⁴ km² for all objectives.
- **RQ3 (predictability).** Can a manager anticipate, before deployment, where satellites will help, using distance, gauge-only skill or calibration-year performance? *Answer so far:* partly (ρ ≈ 0.35; same sign about 65 % of the time). A calibration-year gate avoids losses but captures only part of the gain.
- **RQ4 (what a gauge provides).** In the ungauged case, how much error comes from the local datum/offset versus dynamics, and can satellites reduce either? *Answer so far:* mostly offset; satellites do not fix it.

## 5. Contributions

1. The first wetland-stage analogue of the precipitation break-even literature: **an equivalent-gauge (substitution) metric** evaluated on real gauge subsampling. It uses 149 networks (random, balanced and nested) and actual Sentinel-1, Sentinel-2 and MODIS data, not simulated satellite availability.
2. The incremental value is measured with a placebo control. This separates satellite information from the artefacts of the residual model, a control the closest competitor (Abrahamson & Stegen 2026, preprint) does not use.
3. The result is shown to hold across monitoring objectives: continuous error, cost-weighted low-water detection, persistent events, dry/inundated status and hydroperiod.
4. An operational protocol with actual acquisition dates (MODIS composite-day correction: 4.07 cm), observation age, no future data, and calibration-year gating.
5. Practical guidance: in the EDEN-like regime (5 or more gauges per 10⁴ km²), satellite effort should go to spatial interpolation of *dynamics* in gaps and ungauged interiors, not to replacing gauges. The value of new gauges lies mostly in their local offset.

## 6. Paper outline

1. Introduction: the substitution question; precipitation break-even studies; the wetland gap (literature review §4).
2. Study area and data: EDEN QC, the D-type check, BCA18; satellite acquisition (Table 2, Fig. 1, Fig. 2).
3. Methods: the pre-registered protocol; network configurations; G and the fusion family; placebo; matched and operational modes; metrics; bootstrap; N\*(ε) and non-inferiority.
4. Results:
   - E1 pilot reproduction and failure to generalize (Fig. 3);
   - E2 incremental information vs placebo (Fig. 4);
   - E3 density curves and crossover (Figs. 5, 6, 10);
   - E4 predictors and anticipation (Fig. 7);
   - E5 substitution across objectives (Fig. 8, Tables 5–6);
   - Scenario B (Table 8).
5. Discussion:
   - why optical and C-band signals saturate under emergent vegetation;
   - comparison with precipitation break-even densities (~2 gauges/10⁴ km² for IMERG vs ~3–5 here);
   - implications for network design and decommissioning;
   - limitations.
6. Conclusions.

## 7. Abstract (250 words, actual results only)

Satellite observations are often proposed as a substitute for costly ground monitoring of wetland water levels, but their value relative to existing gauge networks is seldom quantified. We tested this in the Everglades using 125 quality-controlled EDEN marsh gauges (2017–2025) and actual Sentinel-1, Sentinel-2 and MODIS observations. Forty-one evaluation stations were predicted using 149 subsampled reference networks of 0–84 gauges. Gauge-only models were compared with satellite residual correction, direct fusion and calibration-gated fusion under a pre-specified protocol. A seasonally permuted placebo separated satellite information from modelling artefacts. A MODIS pilot improvement at one station (MAE 9.7 to 8.4 cm) did not generalize: across 125 stations the median change was −0.08 cm. Satellite features explained gauge-only errors beyond the placebo only without reference gauges (Sentinel-1 residual R² 0.14 vs −0.12). With no gauges, operational fusion reduced MAE from 12.3 to 10.8 cm and improved low-water, dry/inundated and hydroperiod skill. The benefit vanished between 3 and 5 gauges per ~10,700 km², about 19–26 km to the nearest gauge, and became negative at higher densities (−0.4 to −0.8 cm with all 84 gauges). Satellite-assisted networks were never non-inferior to networks with one more gauge (0.5-cm margin), so no gauge was replaced. Benefit increased with distance to gauges and gauge-only error and was only partly predictable from a calibration year. For ungauged sites, error was dominated by a station-specific offset (~20 cm) that satellite features could not recover. In dense wetland networks, current optical and C-band observations complement but do not substitute for gauges.

## 8. Strengths, limitations and risks

**Strengths**
- Actual data throughout.
- A pre-specified protocol with logged deviations.
- Placebo control.
- Many networks rather than one.
- Operational timing (actual acquisition dates, observation age).
- Robustness to station exclusion and to the choice of metric summary.

**Limitations to fix or state**
1. The residual model over-corrects (placebo R² ≈ −0.1). A stronger fusion model (e.g., shrinkage or stacking on in-sample residuals, or a state-space model) could narrow the dense-network losses. It is unlikely to create gains, given the placebo parity.
2. The calibration year is a single year (2022), so conformal intervals under-cover (0.73–0.86).
3. Satellite features were extracted only at evaluation stations. Reference stations' satellite data were not used, for example for satellite-informed interpolation.
4. Landsat/HLS and L-band (NISAR, ALOS-2) were not tested, and SWOT was not tested. These are the sensors most likely to change the answer under vegetation.
5. Only one wetland system was tested; CRMS (sparser network, different vegetation) was not attempted.
6. The QC gap (BCA18) shows that level-shift detection against neighbours should be added.
7. 22 % of target values are provisional.

**Risks**
- Reviewers may see the negative result as a weak fusion model. Mitigation: the placebo parity argument, plus at least one stronger fusion baseline.
- Overlap with Abrahamson & Stegen (2026). Mitigation: emphasize the gauge-conditional and break-even framing.

## 9. Next steps (priority order)

1. Add a stronger fusion baseline (stacked or shrinkage residual model; Kalman/state-space) and a satellite-informed interpolation baseline that uses satellite data at reference stations too. *About 1–2 days.*
2. Use a longer calibration window (2021–2022) for gating and conformal intervals. Add neighbour-consistency QC.
3. Add Landsat/HLS with the existing code (`src/download_satellite.py`). The STAC access pattern is verified.
4. External validation in a sparse network (CRMS, Louisiana), where the break-even regime is the operating point.
5. Optional: L-band InSAR or SWOT pilot over WCA3A to test whether the physical-sensitivity limit is the binding one.

## 10. Status of the brief's deliverables

| Deliverable | Status |
|---|---|
| Literature review (22 studies, verified DOIs, 5 competitors) | Done |
| Ground data audit and QC | Done (125 targets) |
| MODIS / Sentinel-2 / Sentinel-1 actual data | Done; Landsat/HLS access only |
| Experimental protocol before comparisons | Done, with change log |
| E1–E5 | Done |
| Scenario A vs B | Done (B is a small test, not pre-specified) |
| Figures 1–10 | Done (`results/figures/`) |
| Tables | Table 2 inventory, Table 4 model comparison, E3/E5/E4/E6 tables in `results/tables/`. Table 1 is the comparison table in the literature review. |
| CRMS validation; adaptive fusion model | Not attempted (optional / deferred, as allowed) |
