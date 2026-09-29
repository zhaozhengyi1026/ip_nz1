# Exploratory oracle ceiling

Status: post-reveal descriptive analysis. This oracle was named in the broad
project plan but was not included in `formal_test_analysis_protocol_v1.md` or
the prereveal selection freeze. It is therefore not a formal method comparison
and cannot replace E1--E4.

The oracle ranks each pool by the true absolute human-relative error, with
sample ID used only as a deterministic tie-breaker. It emits aggregate metrics
and no selected IDs or labels.

At the primary 10% budget and error threshold 0.25:

| Pool | Oracle Error Recall | Oracle Precision | Oracle captured mass |
|---|---:|---:|---:|
| Overall (2,600) | 0.3238 | 1.0000 | 0.2329 |
| Seen generators (2,000) | 0.3534 | 1.0000 | 0.2377 |
| Held-out Dreamina (600) | 0.2532 | 1.0000 | 0.2138 |

The best deployable point-estimate method, discrepancy, reaches 0.1544 overall
Recall and 0.1259 captured mass. These are approximately 47.7% and 54.0% of
the corresponding oracle ceiling. On held-out Dreamina the ratios are about
63.3% for Recall and 66.2% for mass. This gap shows substantial room for better
label-free acquisition, but it does not identify a deployable way to close it.

The oracle precision is 1.0 because every pool contains more primary error
events than the 10% budget and the ranking directly uses the outcome. It is not
an achievable baseline, a cost-matched method, or evidence that any proposed
selector can attain this performance.

Rebuild with `scripts/compute_exploratory_oracle_ceiling.py`. Aggregate output:
`research/artifacts/evalmuse_test_2600_exploratory_oracle_ceiling.json`.

