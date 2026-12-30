# Phase 2 — Targeted literature review (Task 9)

Scope: the 10–15 works closest to the phase-2 question: can freely available satellite observations reduce
the number of local water-level measurements needed at a wetland site, and when does satellite information add to
a ground-gauge network? This review extends `reports/literature_review.md` (phase 1); it does not replace it.

**How it was done.** OpenAlex searches were run on 2026-12-30, using ten keyword wordings for wetland/Everglades water
level × SAR/optical/altimetry × gauge/in situ, plus five for network design and limited in-situ calibration. Every DOI
below was resolved in OpenAlex (`get_work` or `resolve_references`). **Reading depth:** every entry was assessed from its
OpenAlex record (abstract and metadata). No full text was read in phase 2, and the table says so. Claims about
these papers are limited to what their abstracts state. Two candidate references could not be verified in OpenAlex and
were dropped rather than cited from memory: Fekete & Vörösmarty (2007, IAHS) and Wdowinski et al. (2008, RSE).

## 1. Closest works

| # | Reference (verified DOI) | Read | What it does | Relation to this study |
|---|---|---|---|---|
| 1 | Jones, J.W. (2015) *Remote Sensing* 7, 12503. 10.3390/rs70912503 | abstract | Evaluates a Landsat surface-water (DSWE) algorithm against EDEN gauge-derived inundation; errors increase with vegetation cover | Same ground truth (EDEN). Targets inundation *extent*, not site water level; no gauge-reduction question |
| 2 | Kim, J.-W. et al. (2014) *Remote Sens. Environ.* 150, 66–81. 10.1016/j.rse.2014.03.031 | abstract (metadata only; closed) | L-band SAR backscatter vs Everglades marsh water level | Physical basis for SAR sensitivity to water level under vegetation. We use C-band Sentinel-1, which is expected to be weaker |
| 3 | Hong, S.-H. et al. (2010) *Remote Sens. Environ.* 114, 2436–2447. 10.1016/j.rse.2010.05.019 | metadata only (closed) | Multi-temporal InSAR water-level *changes* in the Everglades | InSAR gives relative change and needs gauges for absolute level. This is complementary to our level-offset framing, where local data fix c_i |
| 4 | Chen, Y. et al. (2020) *PeerJ* 8, e8616. 10.7717/peerj.8616 | abstract | Sentinel-1 C-VV InSAR in marsh wetlands (Momoge) was **generally unsuitable** for water-level change | Negative evidence for C-band in vegetated marsh, consistent with our weak S1 signal |
| 5 | McCormack, T. et al. (2023) *Remote Sens. Environ.* 299, 113839. 10.1016/j.rse.2023.113839 | abstract | Sentinel-1 flood extent + DTM stage–area curves reconstruct water level at 44 seasonal wetlands. *Generic* (ungauged) calibration NSE 0.80 vs *site-specific* 0.87 | The closest analogue to situations B/C: it explicitly contrasts generic vs site-calibrated satellite water level. Needs open-water seasonal floods and a DTM; it does not ask how many local measurements are needed |
| 6 | Vanderhoof, M.K. et al. (2023) *Remote Sens. Environ.* 288, 113498. 10.1016/j.rse.2023.113498 | abstract | S1 vs S2 open/vegetated water across 12 US sites; vegetated-water omission 28 % (S1) vs 11 % (S2) | Supports our finding that S2 water indices carry more marsh information than S1, with mixed-pixel limits |
| 7 | Liu, Z. et al. (2009) *Ecohydrology* 2, 182–194. 10.1002/eco.56 | abstract | Independent validation of the EDEN water-surface model, RMSE 3.3 cm in central Everglades | The gauge-interpolation benchmark that any satellite method must approach; frames our 0.25–2 cm margins |
| 8 | Telis, P.A. (2006) USGS Fact Sheet 2006-3087. 10.3133/fs20063087 | abstract | EDEN design and purpose | Data source |
| 9 | Sun, W. et al. (2012) *Hydrol. Process.* 26, 3524–3537. 10.1002/hyp.8429 | abstract | Calibrates a hydrological model in an "ungauged" basin using altimetric water level as a surrogate for streamflow | Satellite as a calibration *substitute*. Our question is the reverse: how few local measurements calibrate a satellite-informed model |
| 10 | Kittel, C.M.M. et al. (2021) *HESS* 25, 333–357. 10.5194/hess-25-333-2021 | abstract | Catchment-scale evaluation of Sentinel-3 altimetry for river water surface elevation | Altimetry is the direct satellite water-level route; Everglades marsh has no comparable dense altimetry record at the gauge scale |
| 11 | Mishra, A.K. & Coulibaly, P. (2009) *Rev. Geophys.* 47. 10.1029/2007rg000243 | metadata only | Review of hydrometric network design (entropy, kriging variance, value of information) | Methodological lineage for the nested-network and frontier analyses (Tasks 5, 10) |
| 12 | Huang, Y. et al. (2020) *Remote Sensing* 12, 194. 10.3390/rs12010194 | abstract | Rain-gauge network design combined with satellite precipitation | Closest *network-design-with-satellites* precedent, but for rainfall, not wetland stage |
| 13 | Bertini, C. et al. (2021) *Hydrology Research* 52, 620. 10.2166/nh.2021.113 | abstract | Entropy-based rain-gauge network optimisation using satellite and ground data | As above. Shows that "satellite reduces gauge needs" is framed for precipitation but rarely for wetland water level |
| 14 | Alsdorf, D.E. et al. (2007) *Rev. Geophys.* 45. 10.1029/2006rg000197 | metadata only | Review: measuring surface water from space | Context |
| 15 | Wdowinski, S. & Palomino-Ángel, S. (2025) EGU25-11865. 10.5194/egusphere-egu25-11865 | abstract (conference) | ICESat-2 calibrates Sentinel-1 InSAR water-level change over the Everglades; RMSE 15.4 cm, 7.8 cm after removing long-wavelength bias | The most recent Everglades multi-sensor effort. Error remains well above gauge interpolation (3.3 cm), consistent with our findings |

Methodological references cited for established techniques (no novelty claimed): Wolpert (1992) *Neural Networks*,
stacking, 10.1016/s0893-6080(05)80023-1; Chernozhukov et al. (2018) *Econometrics J.*, cross-fitting,
10.1111/ectj.12097; Gelman & Hill (2006), partial pooling, 10.1017/cbo9780511790942.

## 2. Gap assessment (independent)

1. **Satellite water level in vegetated marsh.** This is well studied as a *retrieval* problem (InSAR, L-band backscatter,
   stage–area from extent). Reported accuracies range from about 4 cm (relative InSAR change) to more than 15 cm
   (absolute). Absolute levels always require some ground reference. None of the works found treats the *number* of
   ground references as the outcome variable.
2. **Generic vs site calibration.** McCormack et al. (2023) is the closest: it quantifies ungauged vs gauged calibration,
   but only as two end-members (K = 0 vs full record). The **K-curve between those end-members, with and without
   satellite input**, is not reported in any work we found. This is the gap phase 2 targets.
3. **Network design with satellites** exists for rainfall (Huang 2020; Bertini 2021) but not for wetland stage.
4. **Not a gap.** "Residual correction", "stacking" and "adaptive shrinkage weights" are standard. Any paper must
   present them as tools, not contributions.
5. **Search limitation.** The searches were keyword-based in a single index (OpenAlex). Grey literature (agency reports
   on CERP monitoring optimisation) may contain relevant network-reduction analyses that we did not find.
