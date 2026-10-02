# Human-on-demand defense for T2I benchmark drift

This repository contains the research plan, dataset-audit pipeline, frozen
experiment manifests, tests, and SuperPOD launch files for studying whether a
small human review budget can defend text-to-image evaluation against evaluator
errors and generator distribution shift.

## Repository layout

- `plan.md`: current research plan.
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

## SuperPOD

The initial scheduled hardware check is:

```bash
module load slurm
sbatch superpod/preflight_job.sbatch
```

See `superpod/README.md` before downloading models or launching inference.
