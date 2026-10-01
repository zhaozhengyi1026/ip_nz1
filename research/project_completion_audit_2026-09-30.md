# Project completion audit — 2026-09-30

This matrix evaluates the current repository against `plan.md`. “Implemented”
means an artifact exists; “verified” additionally requires an appropriate gate,
test, receipt, or external job record. The manual review, repository manuscript,
and clean-clone audit are complete. The original plan's compute-fair comparison
and robustness requirements remain incomplete; a bounded manuscript does not
by itself satisfy those experimental requirements.

## Core research questions

| Requirement | Status | Authoritative evidence | Remaining constraint |
|---|---|---|---|
| E1: agreement/common-error analysis | Verified | `evalmuse_test_2600_error_structure.json`; `formal_test_results_v1.md` | Prompt-complexity and human-rater-disagreement slices were not frozen as separate formal analyses. Any new slice is exploratory. |
| E2: fixed-budget comparison | Verified | Frozen selection evaluation for 3 pools × 3 budgets × 3 error × 3 agreement thresholds; aggregate CSVs | None for the frozen methods. |
| E3: incremental/cost ablation | Partially verified | Disagreement, complexity, atomic-only, discrepancy and combined comparisons; `evalmuse_test_2600_inference_costs.json` | No prereveal cost-matched extra holistic judge, alternate atomic backend, learned predictor, or uncertainty signal. These cannot be added as formal evidence after reveal. |
| E4: generator transfer | Verified within stated scope | 600-row frozen Dreamina holdout and paired prompt-cluster intervals | One fixed held-out generator does not establish random-generator generalization. |
| Primary uncertainty | Verified | 2,000 paired prompt-cluster bootstrap replicates, seed 6910 | CIs crossing zero are inconclusive, not equivalence. |
| Threshold sensitivity | Verified | `evalmuse_test_2600_threshold_sensitivity.csv`, 486 aggregate rows | Shows discrepancy does not dominate at error threshold 0.125. |

## Data and leakage control

| Requirement | Status | Evidence | Remaining constraint |
|---|---|---|---|
| Public human alignment data | Verified for experiment | 32,717 audited EvalMuse rows; overall score range and 3/6-rater counts in `evalmuse_audit.json` | Upstream image redistribution rights are not established by the repository/dataset licenses; raw images remain excluded from Git. |
| Prompt-disjoint development/test | Verified | 400 replacement-development rows, 2,600 formal-test rows, zero prompt overlap | None. |
| Generator holdout | Verified | Dreamina absent from development and complete in 600-row test holdout | Holdout is fixed, not sampled from a generator population. |
| Label-free automatic pipeline | Verified | Bundle validator `valid=true`, raw/calibrated feature receipts, `human_labels_read=false` | None. |
| Prereveal selection freeze | Verified | Commit `578e830`, freeze SHA-256 and one-way reveal receipt | Immutable; no post-reveal method may be promoted to formal status. |
| Row-level label privacy in Git | Verified | `*hidden_labels*.csv/html` ignore rules; tracked outputs are aggregate | Local private files must not be force-added. |
| Training-data overlap disclosure | Verified as unknown | Model-card audit in `task_log.md`; Qwen/Gemma releases postdate public EvalMuse | Cannot claim clean zero-shot independence. |

## Inference and compute

| Requirement | Status | Evidence | Remaining constraint |
|---|---|---|---|
| Two cross-family holistic judges | Verified | Qwen job 625023 and Gemma job 625024, both 2,600/0 | Calibration plateaus and score semantics remain limitations. |
| Frozen atomic pipeline | Verified | Question artifact 1,851 records + 149 failures; atomic job 625151, 2,600/0 runtime failures | Atomic backend shares Qwen with holistic judge A. |
| Image integrity | Verified | Local and SuperPOD 2,600-image validation, 3,536,831,567 payload bytes | Raw images intentionally untracked. |
| Cost accounting | Verified with caveat | Visual calls, token counts, measured inference time, peak memory, generation lower bound | Failed prompt groups lack complete per-call generation timing. |
| SuperPOD work | Complete for frozen experiment | All production jobs terminal; artifacts recovered and hashed | No current GPU job or VPN requirement. |

## Reporting and reproducibility

| Requirement | Status | Evidence | Remaining constraint |
|---|---|---|---|
| Main tables | Verified | Selection, bootstrap, sensitivity and generator CSV exports with receipt | None. |
| Main figures | Verified | Two deterministic PNGs, visual inspection, stable hashes | Formal bootstrap intervals remain in tables/report rather than the budget curve. |
| Negative-result reporting | Verified | Combined fails to beat discrepancy; report and paper outline state this directly | Must preserve this wording in the full manuscript. |
| Post-result novelty search | Current as of 2026-09-30 | `literature_update_2026-09-30.md` | Repeat immediately before submission; arXiv:2609.22512 is the closest conceptual threat. |
| Paper structure | Verified as repository manuscript | `paper_outline_v1.md`; `manuscript_v0.md`, including audited bibliography, exploratory review results, and reproducibility statement | Conversion to a venue template remains pending until a target venue/template is selected. |
| Automated tests | Verified | 114/114 tests on 2026-10-01, repository-local TEMP/MPL cache | Rerun after final reproducibility edits. |
| Failure-case protocol/UI | Verified | Frozen 64-case deterministic sample, completed local blind pass, validation/summarization CLI | One reviewer only; no reliability estimate or adjudication. |
| Failure-case findings | Verified as exploratory | 64/64 validated annotations; aggregate JSON, report and deterministic figure | Deliberately stratified sample; cannot estimate dataset prevalence or replace the frozen labels. |
| Final reproducibility audit | Verified | Fresh GitHub clone at `bc25692`: 111 pass + 3 explicit private-input skips; four tables and three figures rebuilt with exact SHA matches; `final_reproducibility_audit_2026-10-01.md` | Public clone cannot and should not reproduce private row-level label operations. |

## Planned items deliberately omitted from the formal claim

- **Uncertainty acquisition:** no label-free uncertainty score passed a
  development validation gate, so low score was not relabelled as uncertainty.
- **Learned error predictor:** optional and removed before test reveal to avoid
  expanding capacity and tuning surface.
- **Cost-matched extra judge:** required for a matched-cost superiority claim
  but not frozen or run; the manuscript explicitly withholds that claim.
- **Alternate atomic backend/template robustness:** not completed prereveal;
  post-reveal runs could only be exploratory and would require additional GPU
  cost without repairing the formal comparison.
- **External dataset and leaderboard recovery:** optional extensions dropped to
  protect the main isolation protocol and do not affect the stated fixed-pool
  audit question.
- **Oracle:** now supplied only as a labelled post-reveal descriptive ceiling,
  never as a deployable or formal baseline.

## Exit criteria still open

1. Resolve the mandatory cost-control gap in plan sections 1.1, 5.3, 6/E3,
   and 8: measured cost accounting exists, but no matched-cost extra holistic
   evaluation has been run. A post-reveal comparison must be frozen before its
   new outputs are inspected and reported as exploratory. It cannot supply
   prereveal formal evidence retroactively.
2. Resolve the planned small-scale atomic backend/template/calibration
   robustness checks (sections 5.1 and 6/E3), with the same exploratory status
   for new runs. The optional learned predictor and external dataset do not
   need to be implemented merely to complete the project.
3. Select the target venue and convert the repository manuscript to that
   venue's current submission template. The bibliography, citation-coverage
   pass, and reproducibility statement are complete as of 2026-10-01.
