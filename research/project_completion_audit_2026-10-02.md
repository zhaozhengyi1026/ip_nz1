# Current completion audit — 2026-10-02

This supplements, not overwrites, the historical 2026-09-30 audit. Project
completion is not established. Evidence is evaluated against the original
`plan.md`, not against the subset of work already implemented.

## New evidence since the historical audit

| Requirement | Current evidence | Scope and remaining work |
| --- | --- | --- |
| §5.3/E3 extra holistic cost control | Jobs627809/628291, independently verified maps and freezes, 90 resource metrics and 36 bootstrap comparisons, measured 0/2/4-call costs, cost-effect PNG/SVG | Four extra holistic calls cost980.44s versus atomic877.85s full-pool incremental visual time; not exact matched compute. All-pool four-call recall difference intervals cross zero. No matched-cost superiority claim. |
| E3 atomic backend replacement | Gemma same-question supplement; independently verified 108 sensitivity pairs,216metrics and2000-replicate intervals | Exploratory, original formal evidence unchanged. Calibration/missingness dependence disclosed; not intrinsic backend ranking. |
| E3 calibration replacement | Identity/isotonic backend and answering-wrapper sensitivity | Development-only maps rebuilt, no test-label fitting. |
| E3 question template | Answering-wrapper108pairs verified; claim-to-question generation canary77questions reviewed | Answer wording is not question generation. Production629825 currently running; full question-generation results, calibration, freeze and statistics are not yet available. Frozen claim extraction remains unchanged. |
| Compute records | Source-hashed10route dev/test runtime inventory,45costrows,90cost-effectpoints | Measured calls/input tokens/time/load/allocated peak memory available. Atomic generated-token counts were not recorded; explicitly missing, never inferred from decoded strings. End-to-end generation failures and billing remain limitations. |
| Manuscript integration | §5.7 backend/compute and §5.8 closer-resource/wrapper results | Full question-generation supplement pending; no renewed blind-test claim. |
| Regression | 168-test full suite, then2runtime-inventory unit tests | Full suite must be rerun after further edits. Unit tests do not prove completed GPU outputs or semantic equivalence. |

## Requirements requiring renewed inspection before final completion

1. Finish the live question-generation experiment629825. Validate source hashes,
   all prompt groups, unchanged claims/expected answers, visual scores and missingness;
   fit only fixed development labels; independently freeze/verify/evaluate selections.
   Report interpretive wording changes and unchanged claim-extraction limitations.
2. Inspect E1's requested complexity and human-rater-disagreement slices against
   actual artifacts. The historical audit explicitly notes these were not frozen
   as formal analyses. Any additions must be labelled exploratory; lack of a
   preregistration is not permission to silently omit the planned analysis.
   Available error categories come from the deliberately sampled64-case review,
   not population labels; avoid prevalence claims.
3. Recheck the conditional uncertainty acquisition requirement (§5.2): a reliable
   development-validated signal is required when obtainable. Existing decision
   excluded unvalidated/self-reported confidence. Additional prompt channels do
   not automatically create a validated uncertainty baseline. Document evidence
   for inclusion or continued exclusion, without renaming low score uncertainty.
4. Audit complete cost provenance, final figures, all reported numbers and
   reproducibility of the newly added supplement in a clean checkout. The prior
   bc25692 clean-clone audit covers only that historical revision, not new scripts.
5. Refresh literature immediately before submission and apply the selected venue
   template once supplied. A venue choice requires user direction; do not invent
   a target or claim submission readiness without it.

Optional learned predictors and external datasets remain optional per §5.2/E4;
they need not be added merely to generate more results. Preserve shared information
and training-budget controls if a learned selector is later introduced.

## Current active process

Last observed job629825: Running, elapsed9:58, development question generation
255/365 original available prompt groups. This is a historical observation, not
an estimate of completion. Check the same job before any transfer or resubmission.
