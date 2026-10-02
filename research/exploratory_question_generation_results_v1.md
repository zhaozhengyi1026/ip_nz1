# Claim-to-question generation supplement: development checkpoint

2026-10-02. Post-reveal exploratory; test evaluation remains pending.

## Verified development evidence

Job629825 completed its development stages and is generating test questions.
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

## Pending

Analysis tooling is prepared: the original-question development isotonic map was
independently refitted (363available/37unavailable), and the reworded map is also
independently verified. The label-free selection builder and independent ranking
verifier cover108 paired configurations; the evaluation entry point checks both
maps and the selection freeze before opening test labels. Existing-output and
failed-verification rejection paths have dedicated tests. These checks do not
constitute a completed test experiment or semantic-equivalence proof.

Complete test1851-group generation and2600-image scoring, source/coverage/quality
verification, fixed-map application, frozen selections, independent reconstruction,
paired statistics, identity/common-available sensitivity and full measured test
cost. No test effect, superiority, robustness or project-completion claim is made
at this checkpoint.
