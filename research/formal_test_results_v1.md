# Formal-test results v1

Status: aggregate report produced after the preregistered one-way label reveal.
The complete label-blind selection freeze was committed as `578e830` before any
formal-test label was exported. No calibration, threshold, alpha, missingness
rule, method, budget, seed, comparison, or primary outcome was changed after
reveal.

## Test population and primary endpoint

- Formal pool: 2,600 images, including 2,000 seen-generator images and 600
  held-out Dreamina v2.0 Pro images.
- Primary significant-error threshold: absolute audit error greater than 0.25.
- Primary budget: 10% (260 overall, 200 seen-generator, 60 held-out-generator).
- Primary outcomes: Error Recall@10% and Captured Error Mass@10%.
- Uncertainty: 2,000 paired prompt-cluster bootstrap replicates, seed 6910.
- The overall pool contained 803 significant-error events and total absolute
  error mass 502.307. The seen and held-out pools contained 566 and 237 error
  events, respectively.

## E2 primary budget result

| Pool / method | Error Recall@10% | Precision@10% | Captured error mass@10% |
|---|---:|---:|---:|
| Overall — disagreement | 0.1096 | 0.3385 | 0.1068 |
| Overall — complexity | 0.0897 | 0.2769 | 0.0930 |
| Overall — atomic only | 0.0859 | 0.2654 | 0.0945 |
| Overall — discrepancy | **0.1544** | **0.4769** | **0.1259** |
| Overall — combined | 0.1320 | 0.4077 | 0.1176 |
| Overall — random, 100-seed mean | 0.1008 | 0.3114 | 0.1008 |
| Held-out — disagreement | 0.0886 | 0.3500 | 0.1016 |
| Held-out — complexity | 0.1097 | 0.4333 | 0.1083 |
| Held-out — atomic only | 0.0675 | 0.2667 | 0.0808 |
| Held-out — discrepancy | **0.1603** | **0.6333** | **0.1415** |
| Held-out — combined | 0.1350 | 0.5333 | 0.1247 |
| Held-out — random, 100-seed mean | 0.0946 | 0.3737 | 0.0975 |

The development-frozen combined method did not beat discrepancy, the strongest
applicable deterministic baseline. In the primary overall comparison,
combined minus discrepancy was:

- Error Recall: -0.0224, 95% CI [-0.0454, 0.0013];
- Captured Error Mass: -0.0082, 95% CI [-0.0240, 0.0084];
- Precision: -0.0692, 95% CI [-0.1241, -0.0137].

The Recall and mass intervals cross zero and are therefore inconclusive rather
than evidence of equivalence. The precision contrast is unfavorable to the
combined method. Combined did improve point estimates over disagreement, but
the primary overall Recall difference was 0.0224 with 95% CI
[-0.0060, 0.0507], and the mass difference was 0.0108 with 95% CI
[-0.0092, 0.0295]; neither interval excludes zero.

## E1 agreement and shared-error mechanism

The100-seed random baseline varies only selection within the atomic-available
stratum. Its failure-stratum allocation and selected IDs are fixed and shared
across methods; the reported seed mean/variation is conditional on that choice,
not unrestricted uniform sampling or a confidence interval for the whole pool.

At the primary overall10% budget, mean absolute error among **unselected**
images is0.1930 for the100-seed random mean,0.1917 disagreement,0.1947
complexity,0.1944 atomic only,0.1876 discrepancy and0.1894 combined. Values
are from the frozen threshold-sensitivity table's `unselected_mean_error`.
These descriptive values do not measure whole-pool error after score correction,
unbiased population accuracy or ranking validity, and no new interval is claimed.

Holistic disagreement was only weakly related to absolute audit error in the
overall pool (Pearson 0.0323; Spearman 0.0377). At the preregistered agreement
threshold of 0.10:

- 78.31% of all images lay in the holistic-agreement region;
- 79.20% of all significant errors also lay in that region;
- 65.13% of significant errors were common errors under the frozen definition;
- disagreement@10% recovered only 0.96% of those common errors.

The mechanism persisted in the held-out generator: disagreement/error
correlations were -0.0086 (Pearson) and -0.0387 (Spearman), 83.12% of
significant errors lay in the agreement region, and disagreement@10% recovered
none of the held-out common errors. Thus judge agreement was not a reliable
low-risk certificate, and disagreement-only review missed nearly all common
errors.

## E4 held-out-generator transfer

Discrepancy remained the strongest point-estimate method on the 600 held-out
images. Combined minus discrepancy on held-out Recall was -0.0253, 95% CI
[-0.0672, 0.0139], and on captured mass was -0.0168, 95% CI
[-0.0506, 0.0132]. Combined minus disagreement improved held-out Recall by
0.0464, 95% CI [-0.0042, 0.0939], while its precision difference was 0.1833,
95% CI [0.0298, 0.3222]. These fixed-generator intervals do not establish
generalization to arbitrary unseen generators.

## Prespecified threshold sensitivity

The discrepancy ranking advantage is strongest for larger errors and is not
uniform across the three frozen error thresholds. At the overall 10% budget:

| Error threshold | Disagreement Recall | Discrepancy Recall | Combined Recall | Random mean Recall |
|---:|---:|---:|---:|---:|
| 0.125 | 0.1136 | 0.1106 | 0.1136 | 0.1010 |
| 0.200 | 0.1103 | **0.1320** | 0.1157 | 0.1008 |
| 0.250 (primary) | 0.1096 | **0.1544** | 0.1320 | 0.1008 |

Thus discrepancy is most useful for the primary large-error event, but it does
not dominate disagreement at the lower 0.125 threshold. Captured error mass is
unchanged when only the event threshold changes because that metric sums the
same continuous absolute errors for each frozen selection.

Agreement-threshold sensitivity also preserves the mechanism qualitatively.
At agreement thresholds 0.05, 0.10, and 0.20, respectively, 50.44%, 79.20%,
and 96.89% of primary significant errors lie in the agreement region;
disagreement@10% recovers only 0.56%, 0.96%, and 4.02% of the corresponding
common errors. The wider threshold mechanically defines a larger agreement
region, so these values should not be compared as independent tests.

## E3 measured cost and failure coverage

- Two-holistic baseline: 5,200 visual calls and 921.11 measured inference
  seconds.
- Atomic scoring increment: 10,462 visual calls and 877.85 measured inference
  seconds, or 2.012 times the visual calls and 0.953 times the measured
  inference time of the two-holistic layer.
- Prompt-only claim/question generation: 7,404 measured successful generation
  calls and at least 26,485.41 inference seconds. This is a lower bound because
  failed prompt groups do not retain complete per-call timing.
- Frozen question generation succeeded for 1,851/2,000 prompt groups and failed
  for 149. At image level, 209/2,600 rows had atomic information unavailable.

Atomic information is therefore materially more expensive in calls, and
prompt-only generation is the dominant measured time cost. No independently
frozen matched-cost extra-holistic baseline was run before label reveal, so no
matched-cost superiority claim is made. The atomic-derived discrepancy signal
was useful as a ranking signal, but adding the frozen disagreement weight did
not improve the primary endpoint over discrepancy alone.

## Prespecified generator slices

The agreement-region failure was not confined to a single generator. At the
primary thresholds, the fraction of each generator's significant errors that
fell inside the agreement region ranged from 63.33% (Kandinsky3) to 87.50%
(SD v1.5). The held-out Dreamina v2.0 Pro slice was near the upper end at
83.12%. Common errors accounted for 44.12% to 74.42% of significant errors in
the seen-generator slices and 68.78% in Dreamina. These are prespecified
descriptive slices; the seen-generator samples are only 104--106 images each,
so they are not treated as separately powered generator-level tests.

## Interpretation

The formal test supports the problem diagnosis more strongly than the proposed
combined selector. Agreement between holistic judges leaves a large shared
blind spot, and a discrepancy signal can prioritize errors better than random
or disagreement-only review at the observed 10% budget. However, the exact
development-frozen combined rule is not superior to discrepancy alone and is
costly to construct. The defensible contribution is therefore a quantified
shared-error audit failure and a carefully delimited discrepancy-based signal,
not a claim that the combined method is universally or significantly better.

All numbers above are aggregate. Row-level formal labels and joined error data
remain ignored by Git.

## Reproducible aggregate tables

Run `python scripts/export_formal_test_tables.py` to rebuild the selection,
threshold-sensitivity, bootstrap-contrast, and generator-slice CSV tables from
the three tracked aggregate JSON artifacts. The exporter rejects any source
that does not record successful prereveal freeze verification, never reads the
row-level label file, and writes a receipt containing source and output SHA-256
hashes.

The aggregate-only plotting script `python scripts/plot_formal_test_results.py`
rebuilds [budget curves](figures/formal_budget_curves.png) and the
[generator agreement-error plot](figures/agreement_errors_by_generator.png).
