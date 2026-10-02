# Claim-to-question generation supplement: production results

2026-10-02. Post-reveal exploratory; production and paired evaluation completed.

## Verified development evidence

Job629825 completed development and test stages (Slurm elapsed1:38:45).
Existing frozen claims are unchanged; only the claim-to-question instruction is
changed. This does not test alternative semantic decomposition. Original atomic
answering instructions and the original holistic audited target are unchanged.

Development source coverage:365 original successful prompt groups,35 inherited
failed groups,0 newly failed groups. There are1581 generated questions;904 strings
match their original question exactly. All400 visual rows passed manifest/model/
question mapping validation with0 runtime failures,0 nonbinary first words and
0 answer mass<0.5. Lowest mass is0.941112. The37 images without valid original
questions remain unavailable. A generation-bound isotonic map fitted363 available
development samples; an independent source/map reconstruction passes.

The77-question generation canary was reviewed by the agent, not an independent
human. One top-view question becomes an interpretive style formulation; preexisting
8K/dated-magazine/abstract-theme claims remain questionable. Full structural checks
are not proof that all generated questions are semantically equivalent.

## Measured development cost

New question generation:365 attempts,753.00s inference,116588 input tokens,
45610 generated tokens,10.54s loading,17,758,831,104 peak allocated bytes.
Visual scoring:400 images/1581 calls,129.97s inference,1432213 input tokens,
10.88s loading,17,924,614,656 peak allocated bytes. Atomic generated-token counts
were not recorded and remain explicitly unknown.

Combined incremental inference is882.98s. This excludes inherited original claim
extraction and repair, original holistic scoring and loading; it is not end-to-end
time or Slurm billing. Validation-failed new generation attempts must be counted
when present; inherited failed groups incur no new generation attempt here.
Do not extrapolate these development measurements into a claimed test cost.

## Test coverage and quality

Test generation attempted1851 originally available groups:1850 passed and1 failed
strict validation. The149 inherited failed groups were not regenerated. Successful
groups contain8129 questions,4662 exactly matching original text (57.35%).
The newly failed blackboard-text group03244 produced period-terminated questions;
it remains missing, without validator relaxation or post-result regeneration.

All2600 visual rows passed source/manifest/full-question membership and independent
probability/mean/minimum reconstruction:10457 calls,0 runtime failures.
Unavailable images number210 at mass thresholds0.1/0.5 and211 at0.9.
At0.5 the paired union-unavailable pool is210, leaving2390 common-available images.
Runtime source hashes, unchanged claim structure, fixed development maps and all
108 label-free paired rankings were independently checked before label evaluation.

## Paired error-recall results

Primary configuration: mass0.5, development isotonic, union-unavailable shared
fallback; original holistic target unchanged. Difference is reworded minus
original, in percentage points. Intervals use2000 prompt-cluster replicates,
seed6910, and are exploratory pointwise intervals without multiplicity correction.

| All-pool budget | Original recall | Reworded recall | Difference [95% CI] |
| --- | --- | --- | --- |
| 5% | 8.47% | 7.97% | −0.50 [−1.74, 0.76] pp |
| 10% | 14.82% | 15.32% | 0.50 [−1.12, 2.16] pp |
| 20% | 27.90% | 27.40% | −0.50 [−2.34, 1.23] pp |

All nine primary pool/budget error-recall difference intervals cross zero.
At10%, seen-generator difference is−0.53pp [−2.46,1.42], and heldout-generator
difference is0.00pp [−2.32,2.40]. This does not establish improvement or equivalence.
For all-pool10%, identity/shared-fallback gives−0.75pp [−1.64,0.13];
isotonic/common-available gives0.41pp [−1.13,2.03], and identity/common-available
gives0.00pp [−1.14,1.13]. Threshold0.9 removes one additional image; it does not
change the all-pool/shared-fallback10% point estimate. Report sensitivity, not a
post-hoc winning configuration. Full artifacts contain216 metrics and108 paired
comparisons; they are not a new blind confirmatory experiment.

## Measured test incremental cost

Question generation:3855.08s,594340 input/233118 generated tokens, including the
validation-failed attempt. Visual scoring:860.44s,10457 calls,9652190 input tokens.
Combined4715.53s (78.59min) incremental inference, excluding inherited claim
extraction, shared holistic scoring and loading. Generation/visual loading costs
are10.70/11.84s and peak allocated memory17,805,631,488/17,932,151,296 bytes.
Visual generated-token counts remain unknown. This is not end-to-end billing time.
The cost receipt was independently reconstructed from all recorded attempts/calls.

## Verification boundaries and remaining integration

Analysis tooling was executed: the original-question development isotonic map was
independently refitted (363available/37unavailable), and the reworded map is also
independently verified. The label-free selection builder and independent ranking
verifier cover108 paired configurations; the evaluation entry point checks both
maps and the selection freeze before opening test labels. Existing-output and
failed-verification rejection paths have dedicated tests. These checks do not
constitute semantic-equivalence proof or independent replication of model inference.

Complete production, map application, selection freezing and paired statistics
are now available. All216 point-metric rows and108 observed comparisons were
independently reconstructed; all324 bootstrap metric intervals were independently
rebuilt using direct resampled cluster sums and a separate quantile implementation.
The manuscript incorporates these results in§5.11. Remaining work includes
additional source/question semantic review and final reproducibility/number audit.
Structural/numeric validation is not semantic proof;
an agent-only production spot check of20 hash-selected changed questions found
potential resolution literalization and an appearance-to-“described as” shift,
alongside inherited role/texture verifiability concerns. The sample is diagnostic,
not a population failure-rate estimate or independent human adjudication (see
`question_generation_production_semantic_review_629825.md`).
claim extraction was held fixed, so this is wording sensitivity, not full
decomposition robustness. No superiority, equivalence or project-completion claim
is warranted by the current evidence.
