# Automatic feature protocol freeze v1

Frozen on 2026-09-26 after the seven-prompt engineering gate in job `614938`.

## Frozen components

- Claim/question model: `Qwen/Qwen3-VL-8B-Instruct` at revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`.
- Claim pipeline: schema v6 in `scripts/generate_atomic_claim_questions.py`.
- Validation and deterministic quoted-text expansion: `scripts/atomic_claims.py`.
- Holistic judges and revisions remain those already validated in jobs `614666` and `614667`.
- Atomic image scoring remains next-token expected-answer probability as implemented in `scripts/run_atomic_smoke.py`.
- Smoke gate evidence: `qwen3vl-atomic-claim-questions-smoke-614938.json` and `atomic_claim_question_audit_smoke_614938.json`.

The smoke gate is 7/7 prompt-only audit pass, 0 structural failures, 32 valid questions, one retained invalid non-visual claim, and exact deterministic repeat for the first prompt. No image or human label was used in this audit.

## Data-isolation correction

During resource estimation, `evalmuse_pilot_400.csv` was accidentally displayed and exposed its development human scores. Those 400 prompt groups are permanently marked contaminated for method development and threshold selection. Their scores must not be used in analysis, calibration, ablation, or reporting of development performance.

Replacement pool:

- Manifest: `research/artifacts/evalmuse_replacement_development_400_manifest.csv`
- Seed: `17011`
- 400 rows and 400 unique prompt groups
- zero overlap with all 400 contaminated prompt groups
- zero overlap with experiment test prompt groups
- no human/score/label columns
- SHA-256: `353c41324790684b3656f18b4508787d5621c0d97664a347eac3e3fa1e00c26d`

The replacement pool was selected from the visible manifest only. Its labels remain unopened.

## One-way label gate

1. Acquire replacement images and generate all automatic features without labels.
2. Validate schemas, failure rates, probability quality, coverage statistics, and feature arithmetic.
3. Freeze the replacement automatic-feature CSV and its hash.
4. Only then extract/open replacement development labels for calibration and threshold selection.
5. Keep all test labels sealed until every method, threshold, audit budget, and analysis script is frozen.

Any change to scoring semantics or selection features after step 4 requires a new development pool. Engineering-only retries that preserve the frozen semantics must be logged with their failure reason and artifact lineage.
