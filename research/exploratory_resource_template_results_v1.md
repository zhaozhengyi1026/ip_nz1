# Resource and answering-wrapper supplement: results v1

2026-10-02. Post-reveal exploratory, not a new blind test. Original target and formal results unchanged.

## Verification

Production 628291 completed with exit 0:0 (34:47 batch). All six development/test outputs passed identity, revision, manifest and probability validation; atomic outputs also passed frozen question coverage. Runtime source verification covered ten files. Three development-only isotonic maps were independently re-fitted, and 7800 calibrated test rows reconstructed. Independent score and ranking verification covered 2600 feature rows and 90 selection groups. Evaluation yields 90 metric rows and 36 comparisons with 2000 paired prompt-cluster replicates, seed 6910. Intervals are exploratory and unadjusted.

## Closer-resource comparison

On all 2600 images, original atomic versus the four-extra-holistic-call control captures 8.09/14.07/25.53% versus 5.85/12.08/22.17% of large errors at 5/10/20% human budgets. Recall differences are +2.24/+1.99/+3.36 percentage points, with 95% intervals [-0.25,4.68]/[-1.15,5.08]/[-0.65,7.32]. Every interval crosses zero: superiority is not established under this comparator. This is not proof of equivalence.

Eligibility requires available original atomic answers and at least four questions; otherwise both controls use original disagreement. There are 1806 eligible images. Original atomic calibration remains the formal mapping; wrapper comparisons use separately fitted development isotonic maps.

Full-pool upfront incremental visual inference costs are 506.78 s for two extra holistic calls per image, 980.44 s for four, and 877.85 s for original atomic. Four-call holistic/original atomic time ratio is 1.117; counts are 10400 versus 10462, but input tokens are 6,930,126 versus 9,651,742. On the same 1806 eligible images, four-call holistic costs 683.01 s and atomic 751.13 s. These measurements are descriptive, not exact matched compute. Full-pool costs, not merely selected-image costs, are attached to all 90 cost–effect points. Shared original holistic inference, loading and claim-question generation are excluded from these incremental figures; end-to-end cost superiority is not claimed.

## Answering-wrapper wording

Verification-minus-original wrapper recall differences on the full pool are -0.12/+0.25/+0.37 percentage points, with intervals [-1.43,1.18]/[-1.64,2.13]/[-1.84,2.68] at 5/10/20%. No clear improvement or equivalence is established. New wrapper costs 871.65 s, 10462 calls and 9,850,683 input tokens. It introduces no nonbinary first words or mass<0.5 answers; lowest mass is 0.9999851. All 209 unavailable images come from existing missing generated questions, unchanged at mass thresholds 0.1/0.5/0.9.

Independent wrapper sensitivity reconstruction verifies 108 pairs (216 metric rows), each bootstrapped with 2000 prompt-cluster replicates. At 10% budget and mass threshold 0.5, identity shared-fallback recall difference is +0.125pp, CI [-1.378,1.754]; identity common-available +0.405pp, CI [-1.423,2.148]; isotonic shared-fallback +0.249pp, CI [-1.643,2.128]; isotonic common-available +0.405pp, CI [-1.446,2.362]. Common availability is 2391 images. These checks do not establish superiority or equivalence.

This changes only answer instructions for the same questions. It does not itself test a different claim-question-generation template. The subsequent fixed-claim question-wording experiment is complete and reported in `exploratory_question_generation_results_v1.md`; full claim-extraction robustness remains untested. Verified resource/wrapper findings are integrated in manuscript section 5.8.

## Runtime inventory and figure

`exploratory_resource_runtime_inventory.csv` records ten development/test route measurements with source hashes, calls, input tokens, loading and peak allocated inference memory. Holistic generated-token counts come from stored IDs. Atomic outputs did not store generated IDs/counts: these entries are explicitly unrecorded, not reconstructed from decoded text. The cost figure `research/figures/exploratory_resource_cost_effect.png` shows 15 fixed full-pool route/budget points; it is point estimates only, with paired uncertainty in the separate bootstrap artifact. These additions do not provide complete end-to-end billing or missing atomic token measurements.

## Artifacts

- `research/artifacts/exploratory_resource_template_metrics.csv`
- `research/artifacts/exploratory_resource_template_bootstrap.json`
- `research/artifacts/exploratory_resource_template_cost.csv`
- `research/artifacts/exploratory_resource_template_cost_effect.csv`
- Private raw outputs, calibration receipts and selection freeze: `Temp/resource-template-production-628291`.
