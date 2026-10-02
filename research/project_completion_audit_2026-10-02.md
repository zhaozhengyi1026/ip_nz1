# Current completion audit — 2026-10-02

This supplements, not overwrites, the historical 2026-09-30 audit. Project
completion is not established. Evidence is evaluated against the original
`plan.md`, not against the subset of work already implemented.

Current requirement-by-requirement status is in
`plan_delivery_matrix_2026-10-02.md`. Older “Running/pending” entries below are
historical snapshots; completed-production updates supersede them. In particular,
full prompt isolation is not achieved, despite the older September30 audit's
claim of prompt-disjointness. Only group-ID disjointness is verified.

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

## Subsequent verified updates (same date)

- E1 complexity/human-score-spread: raw individual-score joins verified for2600
  images,93 fixed-bin aggregates independently reconstructed; manuscript§5.9
  integrates these as post-reveal descriptive evidence, not formal slicing.
- Conditional uncertainty: fixed mean response-entropy candidate evaluated only
  on development400. Primary10% recall13.46% versus uniform expected10%, paired
  difference95% CI[-2.60,10.41]pp; fixed gate fails. This provides a bounded
  reason not to promote this candidate, not proof all uncertainty is unusable.
  Manuscript§5.10 discloses timing and limitations.
- Clean checkout: a11f7a0,174tests/171pass/3private-input skips, public costPNG
  reproduced byte-identically and deterministicSVG reproduced across local/clone.
  Later code and the still-live question experiment require a renewed final audit.
- Question generation: development365groups/1581questions complete,0new generation
  failures;400visual rows validated,363available development isotonic rebuilt
  independently. Test phase remains incomplete. Last observation629825 Running
  elapsed30:00, test generation388/1851. Do not interpret an earlier checkpoint
  above as current progress.
- Original-question exploratory development calibration: independently refitted
  from the source400 rows and reference labels;363available/37unavailable and
  all isotonic thresholds match, with source/manifest/label hashes verified.
  Reworded evaluation now checks both development maps before validating frozen
  rankings and reading test labels.
- Prepared question-generation analysis tools: label-free108-pair freeze,
  independent source/membership/budget/ranking reconstruction, and216-metric/
  108-comparison evaluation. These are implemented but have not been executed on
  complete test outputs. Do not count tool readiness as completed test evidence.
- Latest local regression180/180passes. Dedicated tests demonstrate that existing
  outputs are preserved and failed verification prevents test-label reads and
  output creation. The earlier clean-checkout audit does not cover these changes.
- Later process observation:629825 Running elapsed49:13, test questions951/1851.
  This is not a completion estimate; image scoring still follows generation.

Primary open work is now full question-generation test completion/evaluation,
final source/cost/number/reproducibility verification and eventual venue format.
Missing historical atomic generated-token measurements remain a disclosure,
not values that may be fabricated. None of these updates upgrades post-reveal
supplements into original formal evidence.

## Current near-duplicate isolation gap and sensitivity

Original plan§4.2 requires exact and near-duplicate prompt isolation. Group-ID
disjointness is verified, but does not prove that requirement: the label-free
text audit found ten similarity candidates involving nine test groups, including
one whitespace/case-equivalent development/test pair. Thus full isolation is
not achieved; the manuscript explicitly discloses this limitation.

Post-reveal exclusions of the equivalent group and all candidate groups are now
complete:1890 frozen rankings,1890 metric rows,54 observed comparisons and162
bootstrap intervals independently reconstructed. All18 configurations are
reported; combined recall remains below discrepancy. This is retrospective
sensitivity, not a repaired formal split or proof that no further near-duplicates
exist. Prospective isolation would require a separate study, not relabeling these
results. Current deliverable scope must retain this unmet requirement explicitly.

## Completed production update

Job629825 is now Completed, elapsed1:38:45;2600visual rows,10457calls and0runtime
failures. Test generation1850successful groups/149inherited failed/1new failed;
8129questions/4662identical strings. Failed questions were not repaired post-effect.
Runtime12sources, full question membership, probability aggregates, fixed original
and reworded development maps, and108paired frozen rankings passed independent
checks. All216 point metrics/108observed comparisons and324bootstrap metric
intervals were independently reconstructed. Test measured incremental inference
4715.53s includes failed generation but excludes inherited extraction/shared
holistic/loading. The report and manuscript§5.11 disclose no stable improvement
and no equivalence claim.

An agent-only20-question hash-selected changed-wording review identifies possible
resolution literalization and appearance-to-description shifts, plus inherited
extraction concerns. This is not independent human adjudication or a population
semantic error-rate estimate. The manuscript limitation now reflects that wording
sensitivity was tested while extraction robustness was not.

Remaining completion evidence: renewed final clean-checkout/numeric/report audit,
complete current plan-to-deliverable inspection, submission-time literature refresh
and user-selected venue formatting when required. Earlier live-job observations
above are historical and must not be treated as current waiting requirements.
