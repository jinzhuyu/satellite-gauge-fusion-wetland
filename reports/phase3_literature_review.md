# Phase 3 – Literature and novelty review (Task 11)

All references below were checked against OpenAlex on 2026-12-30 (DOI, authors, year, venue). Where only the title
and index keywords were available (no abstract retrieved), the summary says so and makes no claim about results.
No forward/backward citation network was exhaustively traversed; the search used 8 keyword formulations
(wetland water level + SAR/ML + gauge; Everglades satellite water level; reliability/chance-constrained monitoring
network design; value of information + sampling frequency; few measurements + ungauged calibration; CRMS;
temporary gauging; hydroperiod remote sensing accuracy), 634 hits screened by title, plus related-works lists of the
closest papers. **Limitation:** grey literature and non-English work are under-represented; the review is not
systematic.

## 1. Closest papers

| # | Reference | Problem / data | Method | Key result (as stated in abstract) | Relation to this project | Difference |
|---|---|---|---|---|---|---|
| 1 | Seibert J., Beven K.J. (2009). Gauging the ungauged basin: how many discharge measurements are needed? *HESS* 13:883–892. doi:10.5194/hess-13-883-2009 | Swedish catchments, discharge | Rainfall–runoff model calibrated on a few discharge samples | A small number of measurements captured much of the information of a full record | Same question ("how many local measurements?") | Streamflow, no satellite, no reliability-of-sites criterion |
| 2 | Pool S., Viviroli D., Seibert J. (2017). Prediction of hydrographs and flow-duration curves in almost ungauged catchments: which runoff measurements are most informative for model calibration? *J. Hydrol.* 554:613–622. doi:10.1016/j.jhydrol.2017.09.037 | Swiss catchments | Calibration on selected subsets of runoff observations | Measurement timing/selection matters | Analogue of our strategy comparison (REG/SEA/LOG) | Streamflow; not water level; no cost/reliability frontier |
| 3 | Pool S., Viviroli D., Seibert J. (2019). Value of a limited number of discharge observations for improving regionalization: a large-sample study across the United States. *WRR* 55:363–377. doi:10.1029/2018wr023855 | 579 US catchments | Regionalised parameters updated with 3–24 observations | A few observations improve regionalisation substantially; returns diminish | **Closest analogue of the "rapid calibration" finding** — makes the 3–7-measurement result an expected, established type of result | Streamflow; no remote-sensing covariates; mean-performance criterion |
| 4 | Rojas-Serna C., Lebecherel L., Perrin C., Andréassian V., Oudin L. (2016). How should a rainfall-runoff model be parameterized in an almost ungauged catchment? *WRR* 52:4765–4784. doi:10.1002/2015wr018549 | 609 French catchments | Weighting of regional prior vs. local point measurements depending on their number | ~10 measurements close >50 % of the gap between ungauged and gauged; regional information becomes insignificant with enough measurements | Our M4 (shrinkage of local offset toward a regional prior) is a direct analogue; "prior value fades with K" is established | Streamflow, rainfall–runoff models; no satellites |
| 5 | Drogue G., Plasse J. (2014). How can a few streamflow measurements help to predict daily hydrographs at almost ungauged sites? *Hydrol. Sci. J.* 59. doi:10.1080/02626667.2013.865031 | French sites | Few-measurement correction of transferred hydrographs | (abstract not retrieved) | Same "almost ungauged" framing | Streamflow |
| 6 | Seibert J., McDonnell J.J. (2013). Gauging the ungauged basin: relative value of soft and hard data. *J. Hydrol. Eng.* doi:10.1061/(asce)he.1943-5584.0000861 | — | Soft vs. hard data for calibration | (abstract not retrieved) | Satellite information as "soft data" | Streamflow |
| 7 | Etter S., Strobl B., Seibert J., van Meerveld H.J. (2020). Value of crowd-based water level class observations for hydrological model calibration. *WRR*. doi:10.1029/2019wr026108 | Swiss catchments | Calibration with categorical crowd water-level classes | (abstract not retrieved) | Low-cost sporadic water-level information | Rivers; crowd data, not satellites |
| 8 | Liu Z., Volin J.C., Owen V.D., Pearlstine L.G., Allen J.R. et al. (2009). Validation and ecosystem applications of the EDEN water-surface model for the Florida Everglades. *Ecohydrology* 2:182–194. doi:10.1002/eco.56 | EDEN gauges | Leave-out validation of the EDEN interpolated surface | >95 % of daily errors within ±5 cm, RMSE ≈ 3.3 cm at gauged locations | **Benchmark**: our site-level MAE (~10 cm at τ = 10) is much worse than EDEN at gauged sites; our method addresses ungauged/new sites, where EDEN accuracy is not established by this validation | Interpolation model, not a monitoring-design study |
| 9 | Kim J.-W., Lu Z., Jones J.W., Shum C.K., Lee H., Jia Y. (2014). Monitoring Everglades freshwater marsh water level using L-band SAR backscatter. *RSE* 150:66–81. doi:10.1016/j.rse.2014.03.031 | Everglades, ALOS PALSAR, EDEN gauges | Backscatter–water-level relationships | (abstract not retrieved; keywords: L-band, InSAR, water-level monitoring) | Satellite water-level retrieval in the same system | L-band; retrieval, not design |
| 10 | Liao H., Wdowinski S., Li S. (2020). Regional-scale hydrological monitoring of wetlands with Sentinel-1 InSAR observations: case study of the South Florida Everglades. *RSE* 251:112051. doi:10.1016/j.rse.2020.112051 | Everglades, Sentinel-1 InSAR, gauges | InSAR water-level-change mapping with tropospheric correction | (abstract not retrieved) | Same system and sensor; InSAR gives relative level change | Phase-based, gauge-referenced; no reliability or effort analysis |
| 11 | McCormack T., Campanyà J., Naughton O. (2023). Reconstructing flood level timeseries at seasonal wetlands in Ireland using Sentinel-1. *RSE* 299:113839. doi:10.1016/j.rse.2023.113839 | 44 Irish seasonal wetlands | SAR flood-area classification + DTM stage–area curve; generic vs. site-specific calibration | NSE 0.80 (generic) vs. 0.87 (site-specific) | Same contrast as our G vs. site calibration; shows site calibration helps | Small seasonal lakes with mapped stage–area; not emergent marsh; no effort/reliability design |
| 12 | Alonso A., Muñoz-Carpena R., Kaplan D.A. (2020). Coupling high-resolution field monitoring and MODIS for reconstructing wetland historical hydroperiod at a high temporal frequency. *RSE* 247:111807. doi:10.1016/j.rse.2020.111807 | Palo Verde (Costa Rica), field loggers + MODIS | Supervised classification trained with field data | (abstract not retrieved) | Field–satellite coupling for hydroperiod | Inundation/hydroperiod, not continuous level; single wetland |
| 13 | Bourgeau-Chavez L.L. et al. (2005). Remote monitoring of regional inundation patterns and hydroperiod in the Greater Everglades using SAR. *Wetlands* 25:176. doi:10.1672/0277-5212(2005)025[0176:RMORIP]2.0.CO;2 | Everglades, ERS SAR | SAR inundation mapping | (abstract not retrieved) | Management objective analogues (Task 6) | Inundation extent, not level |
| 14 | Datta B., Dhiman S.D. (1996). Chance-constrained optimal monitoring network design for pollutants in ground water. *J. Water Resour. Plan. Manag.* 122(3):180. doi:10.1061/(asce)0733-9496(1996)122:3(180) | Groundwater contamination | Chance-constrained optimisation | (abstract not retrieved) | **"Minimise cost subject to P[performance] ≥ β" is an established formulation** in monitoring design | Network location design, groundwater |
| 15 | Bode F., Ferré T.P.A., Zigelli N., Emmert M., Nowak W. (2018). Reconnecting stochastic methods with hydrogeological applications: a utilitarian uncertainty analysis and risk assessment approach for the design of optimal monitoring networks. *WRR* 54:2270–2287. doi:10.1002/2017wr020919 | German well catchments | Multi-objective, scenario-based network design | Recommends multi-objective over single-objective optimisation and scenarios over Monte Carlo for practice | Supports reporting Pareto frontiers rather than a single optimum | Groundwater quality |
| 16 | Schoolmaster D.R., Piazza S.C. (2019). Using maintenance records from a long-term sensor monitoring network to evaluate the relationship between maintenance schedule and data quality. *Environ. Monit. Assess.* 192:54. doi:10.1007/s10661-019-7967-1 | CRMS (Louisiana) continuous sensors | Bayesian hierarchical model of data quality vs. maintenance interval | (abstract not retrieved; keywords: water level, salinity, maintenance intervals) | Field-visit/maintenance cost side of our resource model; uses our external system | Sensor QA, not model calibration |
| 17 | Angelopoulos A.N., Bates S., Fisch A., Lei L., Schuster T. (2024). Conformal risk control. *ICLR 2024*. doi:10.48550/arxiv.2208.02814 | — | Split-conformal control of expected monotone loss | Finite-sample guarantee on expected loss under exchangeability | Candidate for distribution-free design guarantees (Task 5 option) | Requires exchangeability of calibration and target sites — violated by spatial clustering and region holdout; we therefore do **not** claim such guarantees |
| 18 | Bates S., Angelopoulos A.N., Lei L., Malik J., Jordan M.I. (2021). Distribution-free, risk-controlling prediction sets. *J. ACM* 68(6). doi:10.1145/3478535 ; Angelopoulos A.N. et al. (2025). Learn then test. *Ann. Appl. Stat.* doi:10.1214/24-aoas1998 | — | Upper-confidence-bound / multiple testing calibration of risk | — | Our D3 (cluster-bootstrap LCB) is in this spirit but is an approximate, not finite-sample, procedure | Same exchangeability caveat |

Supporting references (verified): Telis P.A. et al. (2015) EDEN v2, USGS SIR 2014-5209, doi:10.3133/sir20145209;
Haider S.M. et al. (2020) EDEN v3, USGS SIR 2020-5083, doi:10.3133/sir20205083; Jones J.W. (2015) Landsat vs. EDEN,
*Remote Sens.* 7:12503, doi:10.3390/rs70912503; Lantz S.M., Gawlik D.E., Cook M.I. (2011) *Waterbirds* 34:439,
doi:10.1675/063.034.0406; Cade B.S., Dong Q. (2007) *J. Anim. Ecol.*, doi:10.1111/j.1365-2656.2007.01311.x;
Steyer G.D. (2010) CRMS fact sheet, USGS FS 2010-3018, doi:10.3133/fs20103018; Snedden G.A., Swenson E.M. (2012)
CRMS hydrologic index, USGS OFR 2012-1122, doi:10.3133/ofr20121122; Lapides D.A. (2022) sporadic streamflow
measurements, *J. Hydrol. Eng.*, doi:10.1061/(asce)he.1943-5584.0002163; Seibert J., Vis M.J.P. (2016) *Hydrol.
Process.*, doi:10.1002/hyp.10887; Manikanta et al. (2026) *J. Hydrol.* 679:136424, doi:10.1016/j.jhydrol.2026.136424.

## 2. What is established (no novelty may be claimed)

1. A few local measurements recover much of the benefit of a long record; diminishing returns (refs 1–4).
2. Regional/prior information matters most when local data are scarce and fades as K grows (ref 4).
3. Site-specific calibration outperforms generic calibration of satellite water-level retrievals (ref 11).
4. Minimising cost subject to a probabilistic performance constraint (chance-constrained / reliability-based design)
   and Pareto (multi-objective) monitoring design (refs 14–15).
5. Distribution-free risk control exists but needs exchangeability (refs 17–18).
6. C-/L-band SAR carries information on Everglades/Louisiana marsh water level (refs 9–10).

## 3. Candidate contributions after the review (empirical/applied, not theoretical)

- An **empirical, site-level reliability** characterisation R(N,K,S;τ) of satellite–gauge water-level estimation in
  emergent wetlands, across reference-network densities, under strict spatial/compartment holdout — we found no
  paper reporting the fraction of wetland sites meeting a tolerance as a function of measurement count and network
  density.
- A **paired, out-of-sample comparison of design rules** (mean vs. empirical vs. conservative vs. CVaR) for
  short-term monitoring at new wetland sites, including regret and shortfall frequency.
- A **replication of the protocol in a second, structurally different system** (tidal/coastal CRMS) by regional
  retraining.
Whether these qualify as a publishable contribution depends on the results (see phase3_research_assessment.md).
