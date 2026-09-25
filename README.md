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
python -m unittest discover -s tests -v
```

## SuperPOD

The initial scheduled hardware check is:

```bash
module load slurm
sbatch superpod/preflight_job.sbatch
```

See `superpod/README.md` before downloading models or launching inference.
