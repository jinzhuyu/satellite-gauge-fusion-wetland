# Phase 5 — Reference audit

**Files**
- Bibliography: `manuscript/main.bib`, 47 entries, all cited.
- Audit table: `manuscript/audit/reference_verification.csv`.
- Manual judgements: `manuscript/audit/reference_support.csv`.
- Citation contexts and abstracts used for the review: `manuscript/audit/reference_contexts.json`.

## Method

1. **Metadata.** All 42 DOI entries were generated from Crossref records (cached in `audit/crossref_cache.json`) by `tools/build_bib.py`; none were typed by hand. Five entries without DOIs (LightGBM, EDEN data, CRMS data, Census boundaries, Planetary Computer) were written manually with URLs and access dates.
2. **Independent match.** Every DOI was resolved in OpenAlex (`tools/ref_audit.py`), and titles were compared with the Crossref titles. Two similarities were below 0.9. Both differ only by a subtitle (Blöschl et al. 2013; Fahle et al. 2015).
3. **Support.** For each citation, the sentence that cites it was compared with the OpenAlex abstract, or with the title where no abstract was available. A reference was not cited on the basis of a generated summary.

## Corrections made

| Reference | Problem | Action |
|---|---|---|
| Fahle et al. 2015 | Text said "applied to wetland observation networks"; the abstract describes a surface- and groundwater-level network at a drained lowland site | Sentence rewritten to match the abstract |
| Staudinger et al. 2025 | Cited in the Discussion as combining regional gauge information with site measurements; the abstract does not support this | Removed from that sentence; kept in the Introduction for comparing learning from limited data across model types |
| Zhang et al. 2023 | Cited for "network design"; the paper is about prediction from few measurements by sparse sensing | Moved to the few-measurements sentence |
| Singh and Bárdossy 2012 | Text claimed that unusual-event calibration "can be more informative"; no abstract was available to check | Reduced to what the title supports; flagged for author check |
| Oudin et al. 2008 | Article number W03413 had not been verified by any tool; Crossref gives only the DOI suffix | Page field removed; DOI kept |
| Zięba 2010 | Pages could not be verified (PDF unreadable); the ę character did not render | Pages omitted; character encoded for LaTeX |
| 5 entries (Brunner 2021, Conrads and Petkewich 2009, Kirchner 2004, McMillan 2012, Westerberg and McMillan 2015) | In the bibliography but not cited | Removed |
| Several | Crossref en/em dashes and curly quotes did not render with T1 fonts | Converted to LaTeX ligatures |

## Items for the authors to check

Support for these was judged from the title alone:
- Pool et al. 2017;
- Singh and Bárdossy 2012;
- Todd et al. 2010.

The standard references (Bayley and Hammersley 1946; Clopper and Pearson 1934; Efron and Tibshirani 1993; Hastie et al. 2009; Gupta et al. 2009) are cited for textbook results. The authors should confirm against the full texts that each citing sentence matches the source.

## Limits of this audit

- Abstract-level checks cannot confirm details stated only in a paper's body.
- No full texts were read.
- Page numbers come from Crossref and were not checked against the publishers' PDFs.
