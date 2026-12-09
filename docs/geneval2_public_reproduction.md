# Public GenEval and GenEval2 reproduction

Run these commands from the repository root with Python 3.12. The numerical
check reads the committed aggregates and manuscript. The plotting command uses
`requirements-analysis.txt`. Each command requires a new output path.

```bash
python scripts/verify_manuscript_geneval2_audit.py --output Temp/public-checks/geneval2-manuscript.json
python scripts/plot_manuscript_geneval2_audit.py --output Temp/public-checks/geneval2-figures
```

The first command checks the paper's tables and selected numerical claims; the
second rebuilds four figures (PNG and SVG). The checker validates the pinned
upstream citation in the paper without requiring a local upstream checkout. Repository users can install the CPU
plotting dependencies in their own environment. The [earlier EvalMuse checks](../README.md#local-verification)
are separate.

## What the package contains

- Original GenEval comparison, paired GenEval2 judge results and challenge summaries.
- Budgeted discovery, directional mechanism checks, score correction and review
  budget feasibility aggregates under [research/artifacts](../research/artifacts/).
- [Scoring and audit scripts](../scripts/) and [cluster launchers](../superpod/).
  See the [paper's evidence map](../research/manuscript_geneval2_audit_2026-11-08.md)
  and the dated protocols for thresholds and study design.

Raw reviewer responses, identity maps, generated inputs and model outputs are
needed for a row-level replay; they are outside this public package. Public
checks verify numerical consistency and regenerable figures, not reviewer
agreement, new model inference or a causal drift effect.
