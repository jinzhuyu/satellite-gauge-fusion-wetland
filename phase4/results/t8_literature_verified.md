# Task 8 — verified literature (OpenAlex, checked 2026-12-31)

Every entry below was resolved in OpenAlex: exact DOI/ID match, with title, year and authors checked.
"Relation" says how the paper bears on this project. Abstract-level reading only; no full texts were read unless stated.

## Closest competitors (few local observations + regional information)
| # | Reference | DOI | Relation |
|---|---|---|---|
| 1 | Seibert J, Beven KJ (2009) Gauging the ungauged basin: how many discharge measurements are needed? HESS 13:883–892 | 10.5194/hess-13-883-2009 | Founding "few measurements" study; finds that a few points hold much of the information and that results depend on which days are chosen. Rainfall–runoff model, Swedish catchments. |
| 2 | Pool S, Viviroli D, Seibert J (2017) Prediction of hydrographs and FDCs in almost ungauged catchments: which runoff measurements are most informative? J Hydrol 554:613–622 | 10.1016/j.jhydrol.2017.09.037 | Timing/selection of informative measurements. |
| 3 | Pool S, Viviroli D, Seibert J (2019) Value of a limited number of discharge observations for improving regionalization. WRR 55:363–377 | 10.1029/2018wr023855 | Closest design analogue: 3–24 observations within one year, combined with regional donors; 579 catchments; finds strong dependence on the sampling year and that 3 observations can equal 24. |
| 4 | Rojas-Serna C, Lebecherel L, Perrin C, Andréassian V, Oudin L (2016) How should a rainfall-runoff model be parameterized in an almost ungauged catchment? WRR 52:4765–4784 | 10.1002/2015wr018549 | Weighting of regional and local information as a function of the number of point measurements; about 10 measurements close more than 50% of the gap. Direct conceptual precedent for our M4 Bayesian shrinkage. |
| 5 | Perrin C et al. (2007) HSJ 52:131 | 10.1623/hysj.52.1.131 | How much calibration data is enough (record-length dependence). |
| 6 | Juston J, Seibert J, Johansson P-O (2009) Temporal sampling strategies and uncertainty in calibrating a conceptual hydrological model. Hydrol Proc 23:3093 | 10.1002/hyp.7421 | Weekly/monthly/quarterly subsets, and an "informed observer" subset, constrain calibration nearly as well as the full record. Direct precedent for the REG-K strategies. |
| 7 | Pool S, Seibert J (2021) Gauging ungauged catchments – active learning for the timing of point discharge observations with continuous water levels. J Hydrol 598:126448 | 10.1016/j.jhydrol.2021.126448 | Information-based timing; active-learning and expert dates were similar and clustered at high flow. Precedent for Task 3.4. |
| 8 | Vlah MJ, Ross M, Rhea S, Bernhardt ES (2024) Leveraging gauge networks and strategic discharge measurements … HESS 28:545 | 10.5194/hess-28-545-2024 | Donor-gauge regression plus discrete measurements gives "virtual gauges"; linear regression beat deep learning because it fits target data. Very close in spirit to calibrating a regional predictor with local spot measurements. |
| 9 | Zhang K, Luhar M, Brunner MI, Parolari AJ (2023) Streamflow prediction in poorly gauged watersheds through data-driven sparse sensing. WRR 59 | 10.1029/2022wr034092 | Few measurements plus a regional feature library; optimal timing favours high-magnitude/high-variance periods. |
| 10 | Staudinger M et al. (2025) How well do process-based and data-driven models learn from limited discharge data? HESS 29:5005 | 10.5194/hess-29-5005-2025 | Learning curves and saturation versus training size and selection; random selection beat "information-optimal" selection for HBV. Precedent for Task 2.5 and Task 5 framing. |
| 11 | Etter S, Strobl B, Seibert J, van Meerveld I (2018) Value of uncertain streamflow observations for hydrological modelling. HESS 22:5243 | 10.5194/hess-22-5243-2018 | Observation error versus number of observations. |
| 12 | Stagnitta TJ, Kroll CN, Zhang Z (2018) A comparison of methods for low streamflow estimation from spot measurements. Hydrol Proc 32:480 | 10.1002/hyp.11426 | Baseflow correlation with donor sites from spot measurements: the statistical-hydrology form of "a + b·regional". |

## Statistical lineage (record extension / partial-record correlation)
- Hirsch RM (1982) WRR 18:1081, 10.1029/wr018i004p01081 (MOVE record extension).
- Vogel RM, Stedinger JR (1985) WRR 21:715, 10.1029/wr021i005p00715 (minimum-variance record augmentation; information transfer from correlated gauges).
- Laaha G, Blöschl G (2004/2005) J Hydrol 306:264, 10.1016/j.jhydrol.2004.09.012 (low flows from short records).
- Zhang Z, Kroll CN (2007) J Hydrol Eng 12:190, 10.1061/(asce)1084-0699(2007)12:2(190) (baseflow correlation method).
- Conrads PA et al. (2015) USGS SIR 2014-5226, 10.3133/sir20145226 (EDEN record extension by regression/ANN on clustered stations).

So the calibration model y = a + b·D is standard regression-based record extension / baseflow correlation. It is **not** novel.

## Wetland / study-system
- Liu Z et al. (2009) Ecohydrology, 10.1002/eco.56 (EDEN water-surface model validation).
- Ikeda J, Vijayan L, Kees CE (2026, preprint, Research Square) 10.21203/rs.3.rs-9657508/v1 (CRMS statewide water-level interpolation; IDW MAE ≈ 6 cm; RF_geo better when only one neighbour is available). Not peer reviewed. Directly relevant to the CRMS regional baseline.
- McCormack T, Campanyà J, Naughton O (2023) RSE 299:113839, 10.1016/j.rse.2023.113839 (Sentinel-1 water levels at seasonal wetlands with generic versus site-specific calibration; the closest satellite analogue of "regional versus local calibration").
- Fahle M et al. (2014) EGU abstract (wetland gauge-network ranking by entropy changes seasonally). Abstract only.
- Wdowinski S, Palomino-Ángel S (2025) EGU abstract, 10.5194/egusphere-egu25-11865 (ICESat-2 + InSAR Everglades; RMSE 15.4 cm, 7.8 cm after removing long-wavelength bias). Abstract only.

## Methods / evaluation
- Gupta HV et al. (2009) J Hydrol, 10.1016/j.jhydrol.2009.08.003; Murphy AH (1988) MWR, 10.1175/1520-0493(1988)116<2417:ssbotm>2.0.co;2 (MSE decompositions: our identities are of this established type).
- Arsenault R, Brissette F, Martel J-L (2018) J Hydrol, 10.1016/j.jhydrol.2018.09.027 (hazards of split-sample validation).
- Hastie, Tibshirani, Friedman (2009) ESL, 10.1007/978-0-387-84858-7 (bias–variance).
- Kiang JE et al. (2013) USGS SIR 2013-5013, 10.3133/sir20135013 (network gap analysis).
- Seibert J, McDonnell JJ (2013) J Hydrol Eng, 10.1061/(asce)he.1943-5584.0000861.

## Not verified / excluded
- Stedinger & Thomas (1985) USGS OFR 85-95: not found in OpenAlex; not cited.
- Gelman et al., Bayesian Data Analysis: matched only to the 1995 first edition; cite a specific edition only after checking it.

## Search record
- Forward citations of Seibert & Beven 2009 since 2019: 129 works; the top 50 by citation count were screened by title.
- Forward citations of Pool et al. 2019: 47 works, all screened by title.
- Keyword searches (2 multi-query runs, about 400 titles screened). These cover few-measurement calibration, temporal sampling, partial-record stations, EDEN/CRMS, and wetland SAR water levels.
- No paper was found that combines (i) a pooled regional ML predictor, (ii) a short local calibration of a gauge newly added to a reference network, (iii) satellite features, (iv) matched-N reference-representativeness experiments, and (v) logger-versus-visit equal-effort comparisons in wetlands. The absence of a hit is not proof that no such paper exists.
