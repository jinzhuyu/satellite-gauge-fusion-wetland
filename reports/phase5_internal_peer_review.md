# Phase 5 — Internal peer review and change record

The complete draft (`manuscript/main.pdf`, `supplementary.pdf`) was read from three perspectives:
- a wetland hydrologist;
- a statistician;
- a monitoring practitioner.

For each point, this report gives the reviewer's concern, the response, and the change made (if any). This is a self-review by the drafting process; it does not replace external review.

## Reviewer 1 — Wetland hydrologist

| # | Concern | Response and change |
|---|---|---|
| H1 | T is presented as "year-to-year transfer error". Readers may read it as climate or ecosystem change. | Methods 3.5 already states that T also contains sampling differences between the periods and the sampling error of θ*_C, and that it is not purely environmental. The Discussion repeats this. No change. |
| H2 | Loggers were emulated from the gauge record. Real loggers have datum offsets, drift and data loss. | Accepted. A sentence in Limitations now states this and that it favours the logger options. |
| H3 | EDEN units are management areas separated by structures, so "unit effects" may reflect management. | The text avoids causal claims about unit membership. The Discussion offers water-control structures as a plausible reason for the importance of training coverage. No further change. |
| H4 | Field measurement error at visits is ignored. | Already in Limitations, which also says which terms it would affect (B_K, V_K). No change. |
| H5 | Two systems cannot support general statements. | The Abstract, Conclusions and Limitations restrict conclusions to the two systems. "Three or seven measurements are sufficient" is explicitly denied in the Discussion. No change. |
| H6 | The study-area text described the EDEN data types used as "observed and derived". | Corrected to observed (O) and dry (D), matching the code. |

## Reviewer 2 — Statistician

| # | Concern | Response and change |
|---|---|---|
| S1 | With 7–10 clusters, percentile intervals under-cover. | Already stated in Methods 3.8. A small-G t-corrected bound and a unit bootstrap are reported alongside (Table 4). No change. |
| S2 | Many contrasts are reported without multiplicity adjustment. | Accepted. Methods 3.8 now states that intervals are unadjusted except for the pre-specified satellite contrasts (Holm). |
| S3 | The simultaneous bound covers K along one curve, but cells were also chosen across N, arm and year. | Accepted. The Discussion now states the scope of the simultaneous bound and that screening across those dimensions would need a wider correction. |
| S4 | The beta bound with bootstrap n_eff is presented like Clopper–Pearson. | Methods and the supplement (S7) state that it inherits the bootstrap variance and has no exact coverage. No change. |
| S5 | Is the decomposition exact for the Bayesian estimator? | Yes. The identities are algebraic and hold for any estimator (S7). The numerical residuals are reported (S2). No change. |
| S6 | The reliability gain from 7 to 365 might be a threshold artefact. | The threshold mechanism is quantified (Fig. 4c, S7), and the Results say explicitly that typical sites barely change. No change. |
| S7 | K_eff absolute values depend on the correlation model. | Five models are reported (Fig. 5b, Fig. S3), and the text relies on the ordering, not the values. No change. |

## Reviewer 3 — Monitoring practitioner

| # | Concern | Response and change |
|---|---|---|
| P1 | What should I do at a new gauge? | Section 6.5 gives implications for networks similar to those studied, phrased conditionally. No change. |
| P2 | Costs are not considered. | No defensible cost data were available. Effort is reported in visits, deployments, logger-days and elapsed time (Table S4), and Limitations states that no cost model was applied. No change. |
| P3 | A logger gives a usable record quickly. | The Results and Discussion state the elapsed-time advantage and its practical relevance. No change. |
| P4 | Requirement-driven design (choose the cheapest schedule meeting a target) is what programmes do. | Evaluated out of sample (Section S4, Table S4). No rule met its target on most held-out units, and this is reported in the Results. No change. |

## Additional editorial changes made during the review pass

- **Reference audit corrections:** Fahle, Staudinger, Zhang, Singh and Bárdossy, Oudin and Zięba (see `phase5_reference_audit.md`).
- **Banned phrasing removed** (style guide): "rather than", "robust" except as "cluster-robust". This is now enforced by `tools/check_consistency.py`.
- **Tables reflowed to fit the text width:**
  - Table 2 restricted to N = 3 and 84, with the full version moved to Table S2;
  - Table 3 restructured by system;
  - Table 1 labels shortened.
- **First-page overflow fixed.** The corresponding-author placeholder was merged into the affiliation placeholder.
- **Supplementary figures renumbered** to follow their order of appearance.
