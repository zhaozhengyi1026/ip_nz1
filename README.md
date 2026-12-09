# Human Alignment and Budgeted Auditing in Text-to-Image Evaluation

This project reproduces part of GenEval2 and studies how to use human review to
find errors in automatic evaluators and estimate a generator's human pass rate.

- **Read the paper:** [PDF](research/manuscript_geneval2_audit_2026-11-08.pdf) · [source](research/manuscript_geneval2_audit_2026-11-08.md)
- **Verify tables and rebuild figures:** [public reproduction guide](docs/geneval2_public_reproduction.md)
- **Inspect the results:** [frozen aggregates](research/artifacts/) · [paper figures](research/figures/)

The independently evaluated GenEval2 pool contains 128 images. With the newer
judge, Soft-TIFA GM attained 0.982 AUROC versus 0.952 for holistic VQAScore.
Both judges still shared misclassifications. In the primary 13-review comparison,
the raw holistic–atomic gap found 11 of 21 disagreements versus 7 for
inter-judge disagreement; uncertainty and a stronger directional control limit
the claim. With seven reviews per generator, targeted-plus-random correction
raised the mean estimation error relative to uniform residual correction.

The public package supports aggregate and figure reproduction. The GenEval2
study is a partial independent reproduction on a selected pool with one human
reviewer. It does not establish a temporal drift effect. Raw reviews, identity
maps, generated image pools, model weights, and full logits are kept outside Git.

| Directory | Contents |
|---|---|
| `research/` | Paper, protocols, frozen evidence and figures |
| `scripts/` | Scoring, analysis, verification and plotting tools |
| `superpod/` | Cluster job templates and runtime requirements |
| `tests/` | Existing research pipeline tests |


## Earlier EvalMuse work

This repository contains the research plan, dataset-audit pipeline, frozen
experiment manifests, tests, and SuperPOD launch files for studying whether a
small human review budget can defend text-to-image evaluation against evaluator
errors and generator distribution shift.

## Current research handoff

The current supervisor-reading package starts with the
[concise main manuscript](research/manuscript_review_2026-10-05.md),
[core evidence table](research/core_evidence_2026-10-05.md), and
[Chinese result summary](research/supervisor_summary_2026-10-05.md).
The [delivery guide](research/review_delivery_2026-10-05.md) provides one public
verification command and explicit private-input replay prerequisites;
[acceptance evidence](research/review_delivery_acceptance_2026-10-05.md) records
the selected source revision and reading PDF. The full v12 manuscript below is
retained as the technical supplement. Historical progress is archived; the
current task stops after this documented delivery, as requested.

Start with the [authoritative current status and next steps](research/current_status.md)
and [comprehensive review](research/project_comprehensive_review_2026-10-04.md).
The [Chinese research handoff](research/research_handoff_2026-10-03.md)
and [working manuscript](research/manuscript_v0.md). The original formal study
and fixed-pipeline follow-up are analyzed; neither establishes an incremental
combined-selector benefit over discrepancy alone. This is not equivalence,
an exact matched-compute advantage, or completion of every original requirement.
Unresolved requirements remain in the
[full-scope audit](research/project_completion_audit_2026-10-03.md).

A separately frozen post-reveal
[cached-resource comparison](research/matched_resource_results_2026-10-04.md)
now has an independently checked positive primary contrast against an extra
holistic judge. It does not replace the original results or establish full
production-cost superiority; fresh question-generation cost remains separate.

The later [GenAI development pilot](research/genai_development_pilot_results_2026-10-05.md)
measures all five stages on the same 384 inputs. It finds unfavorable from-zero
atomic cost and no combination advantage; reserve ratings remain unparsed.
The [original-selector diagnostic](research/genai_selector_definition_diagnostic_2026-10-05.md)
is post-result development evidence, not confirmation. See the
[GenAI CPU reproduction boundary and commands](research/genai_cpu_reproduction_2026-10-05.md).
The earlier cached contrast does not establish an increment over the strongest
atomic component on both primary metrics.

The [fresh 48-image human review](research/fresh_human_panel_results_2026-10-05.md)
is now complete and included in draft v12, including uncertain-response sensitivity and shared-mismatch direction. It is single-reviewer exploratory
evidence, not a population model ranking. Raw answers and identity mappings
remain private. See the [updated delivery-scope audit](research/delivery_scope_audit_2026-10-05.md)
for completed work and original requirements that remain unproved.
The [fresh human CPU replay](research/fresh_human_cpu_reproduction_2026-10-05.md)
reproduced four saved outputs byte-for-byte; the full chain requires private
review inputs and saved judge outputs, not just a public checkout.

## Repository layout

Local navigation and file-creation rules:
[文件导航](docs/local_workspace_index.md) ·
[本地文件规则](docs/local_file_rules.md) ·
[agent工作规则](AGENTS.md).
All new local temporary files, caches and environments belong under this
repository's `Temp/` on D:, never the C: system temporary directory.

- `plan.md`: original research plan (historical snapshot; current status is linked above).
- `research/`: literature analysis, inference protocol, task log, and generated
  non-secret experiment manifests.
- `scripts/`: deterministic dataset audit and sampling pipeline.
- `tests/`: unit and CLI integration tests.
- `superpod/`: HKUST SuperPOD preflight and Slurm files.
- `human_on_demand_defense_codexppt_final/`: proposal deck, PDF, and speech.

Raw EvalMuse images, external repositories, model weights, credentials, Slurm
outputs, and label files used to preserve blinded evaluation are intentionally
excluded from Git.

## Local verification

CPU-only analysis dependencies are separate from model inference dependencies:
`requirements-analysis.txt` records the observed Python3.12.3 analysis stack.
It does not install PyTorch, Transformers or model weights. For Windows, run
from the repository on D: and keep the environment and temporary files there:

```powershell
New-Item -ItemType Directory -Force Temp | Out-Null
$env:TEMP = (Resolve-Path Temp).Path
$env:TMP = $env:TEMP
$env:MPLCONFIGDIR = Join-Path $env:TEMP mpl-cache
python -m venv Temp/analysis-venv
& Temp/analysis-venv/Scripts/python.exe -m pip install --no-cache-dir -r requirements-analysis.txt
& Temp/analysis-venv/Scripts/python.exe -m unittest discover -s tests -v
```

If an inherited package mirror fails TLS, use the official PyPI index with
`--index-url https://pypi.org/simple`; do not disable certificate verification.
These CPU dependencies do not replace the pinned SuperPOD runtime for inference.

Run the named public CPU gates together, keeping each result and diagnostic:

```powershell
& Temp/analysis-venv/Scripts/python.exe scripts/verify_public_package.py --output Temp/runs/20261004/public-checks-run01/receipt.json
```

Use a new receipt filename. This command stops at the first failed gate and
preserves its stdout/stderr; it does not download anything, submit GPU jobs,
read private human labels or declare the project complete. It covers public
sample reconstruction, scoped manuscript-number checks and citation numbering.
Full tests and figure rebuilds remain separate commands; passing these gates
does not certify every manuscript number, semantic isolation or model inference.

The fourteen-gate runner includes the follow-up method-count check, which can
also be run on its own:

```powershell
& Temp/analysis-venv/Scripts/python.exe scripts/check_followup_design_counts.py
```

It checks three prose snippets and sampling-receipt count arithmetic, not raw
sampling reconstruction or every number in the methods section.

The new fourteenth gate checks fourteen selected numerical snippets in
manuscript Section5.14 against public matched-resource artifacts. The separate
independent cost/endpoint checker and GPU logits validation remain distinct;
this prose gate does not certify full production-cost matching.

```bash
mkdir -p Temp
python -m unittest discover -s tests -v
```

The post-reveal resource cost figure can be rebuilt from committed aggregate
data alone (requires Matplotlib):

```bash
python scripts/plot_resource_template_cost.py --output-dir Temp/resource-figure-rebuild
```

Use a new output directory: the script refuses to overwrite existing figures.
Raw inference, calibration and selection verification additionally require the
private artifacts listed in the research protocols; public figure reproduction
does not reproduce private row-level analyses. See
`research/supplement_reproducibility_audit_2026-10-02.md` for the audited revision.

## Completed question-wording supplement

The post-reveal claim-to-question production job completed2600-image scoring.
Results and limitations are in
`research/exploratory_question_generation_results_v1.md`; the manuscript includes
them in§5.11. Aggregate metrics, paired intervals and measured costs are committed.
No stable error-recall improvement or equivalence was established. This intervention
holds claim extraction fixed and is not full decomposition robustness.

With the private prerequisites restored at their recorded paths, verification is:

```bash
python scripts/verify_original_atomic_development_calibration.py
python scripts/verify_reworded_development_calibration.py
python scripts/verify_reworded_selections.py
python scripts/verify_reworded_effect_metrics.py
python scripts/verify_reworded_bootstrap_intervals.py
```

These commands require the excluded development/test labels, original automatic
features and private production/calibration/freeze files under `Temp`; they are
not runnable from aggregate files alone. Tests and public aggregates do not
independently reproduce GPU inference or establish semantic equivalence. Production
semantic concerns are documented in
`research/question_generation_production_semantic_review_629825.md`.

## Completed fixed-pipeline follow-up

The separate2600-image, post-original-reveal follow-up is reported in
`research/followup_results_2026-10-03.md` and manuscript§5.13. At10% budget,
combined/discrepancy recall is13.33/13.46%; their paired interval crosses zero,
not establishing superiority or equivalence. Original near-prompt isolation
limitations remain disclosed. Committed `fixed_pipeline_followup_*` artifacts
contain frozen selections, label-free calibrated features, aggregate metrics,
bootstrap intervals and cost/check receipts. Exact-byte preservation is intentional
because receipts hash serialized artifacts, including their line endings.

Public-only lexical grouping and sample reconstruction (requires scikit-learn,
but no images, model weights, GPU or private labels):

```bash
python scripts/verify_fixed_pipeline_followup_sample.py
```

Clean GitHub checkout81cea68 passes this full reconstruction and255 public tests,
with3 private-input tests explicitly skipped. Frozen upstream manifests and the
candidate inventory intentionally preserve exact bytes too; do not normalize
their line endings or regenerate them to silence hash mismatches. See
`research/followup_reproducibility_audit_2026-10-03.md` for actual failures and
repairs, and `research/numerical_artifact_coverage_2026-10-03.md` for the partial
scope of manuscript numerical checking. Public reconstruction is not semantic
isolation certification or GPU replay.

With private follow-up labels restored, independent arithmetic verification is:

```bash
python scripts/verify_followup_analysis.py \
  --features research/artifacts/fixed_pipeline_followup_calibrated_features.csv \
  --manifest research/artifacts/fixed_pipeline_followup_manifest.csv \
  --labels Temp/followup-2600-hidden_labels.csv \
  --freeze research/artifacts/fixed_pipeline_followup_selection_freeze.json \
  --analysis-dir Temp/followup-analysis-20261003 \
  --output Temp/FRESH-followup-verification.json
```

The analysis directory must contain the committed metrics/bootstrap artifacts
restored as `metrics.csv`/`bootstrap.json`. This checks8505 metric rows and18
same-seed lexical-component intervals, not GPU inference or semantic isolation.
Use a fresh output receipt; labels/images are not redistributed. Full scoring
and recovery prerequisites are documented in `research/followup_execution_runbook.md`.

## SuperPOD execution

The initial scheduled hardware check is:

```bash
module load slurm
sbatch superpod/preflight_job.sbatch
```

See `superpod/README.md` before downloading models or launching inference.
