# Whole-pool uniform random supplement (post-reveal)

This addresses the literal uniform-random control in plan§5.2 without changing
the original missingness-stratified baseline or any frozen deterministic rule.
Both original and follow-up results are already known; it is exploratory,
not a new blinded confirmatory experiment or repair of historical compliance.

Before reading labels in this supplement, freeze selections using sorted public
sample IDs, `random.Random(seed).sample`, seeds6910–7009, budgets5/10/20%, and
all/seen/heldout pools. No atomic availability constraint is applied. Each study
has900 selections. Use the unchanged audited score and error/agreement thresholds
0.25/0.10. Report per-seed recall, precision, captured error mass, common-error
recall, unselected mean error and selected missing-atomic count; summarize each
pool/budget over all100 seeds, without choosing favorable seeds or changing
thresholds. Between-seed variation is selection variability, not a bootstrap
confidence interval over future generators. No new GPU scoring or calibration.

Selections remain label-free under Temp; publish only provenance and aggregate
metrics, not private labels. Evaluate only after the freeze is saved and its
source hash/membership/budget/seed grid independently checked. Do not overwrite
existing outputs or substitute this baseline in historical figures.
