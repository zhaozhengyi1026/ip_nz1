# Atomic-generation failure policy v1

Status: pre-label freeze candidate. This policy was derived without reading
replacement-development or test human labels.

## Scope and observed automatic evidence

The schema-v9 replacement-development artifact covers all 400 prompt groups as
365 structurally successful records and 35 persistent `claim_repair` failures
after an identical-input retry. Two of the successful records (`00149` and
`00696`) contain no pixel-verifiable claims and therefore have an empty frozen
question set. Thus 37 rows have no available atomic score. Neither generation
failure nor an empty valid question set is visual noncompliance evidence. These
rows cannot be assigned atomic score zero, one, a cohort mean, or any other
fabricated value.

## Frozen representation

1. Keep every sample in the selector-visible feature table. Never silently drop
   a sample because its prompt-level atomic generation failed.
2. Set `atomic_failure=true` for samples whose prompt has no valid frozen atomic
   question set. Leave `atomic_score`, `atomic_risk`, `discrepancy`, and
   `complexity` empty. The latter is empty because the frozen complexity
   definition is the valid atomic-question count; zero would incorrectly mean a
   successfully parsed prompt with no requirements.
3. Holistic judge fields remain populated when their inference succeeded.
   Holistic failures require their own explicit indicator and are outside this
   policy.
4. The validator rejects both non-finite values and any populated atomic-derived
   feature on an `atomic_failure=true` row.

## Primary all-pool comparison

Use the full evaluation pool and a common atomic-availability stratification for
**every** selection method, including random and disagreement:

- Let `N_f` be atomic-failure rows in a pool of `N`, and total audit budget `B`.
- Freeze the failure-stratum budget as
  `B_f = floor(B * N_f / N + 0.5)` (round-half-up), bounded by stratum size.
- The available-stratum budget is `B - B_f`; only these rows are ranked by each
  method's declared acquisition score.
- Failure-stratum rows are ordered label-blind with the globally fixed seed
  `6910`, independent of the random baseline's replicate seed. Thus every method
  selects the same failed rows at a given budget. Their selection score stays
  empty.
- Record stratum, within-stratum rank, pool counts, allocated counts, and seed in
  selection outputs/metadata.

This preserves all samples and equal total human budgets while preventing any
method from benefiting from a made-up atomic value or from a different eligible
population. It also isolates the scientific comparison: differences between
methods arise only where all declared signals exist.

## Required reporting and sensitivity analyses

- Report the automatic failure rate overall, by generator, and by prompt-level
  complexity proxies that do not depend on successful atomic generation (for
  example prompt length), before label access.
- Report primary Error Recall@B and Captured Error Mass@B on the full pool under
  the common-stratum policy.
- Report a complete-case (atomic-available) sensitivity analysis in which all
  methods use the same reduced pool and the same budget fraction. Label it as
  sensitivity analysis, not the primary result.
- Report the error prevalence and captured error mass of the atomic-failure
  stratum after labels are legitimately revealed. This diagnoses selective
  missingness; it must not be used to retune the frozen policy on test data.
- A failure-only baseline may be shown diagnostically, but it is not a competitor
  to label-free acquisition scores and must not be used to claim superiority.

## Prohibited alternatives

- score-zero, score-one, mean/median, learned, or random-value imputation;
- excluding the 37 atomic-unavailable rows only for atomic-dependent methods;
- letting disagreement rank failure rows while atomic-dependent methods receive
  an arbitrary lowest priority in the primary comparison;
- rerunning or manually repairing only failures chosen after viewing human
  labels;
- treating question-generation failure as evaluator error.

The implementation lives in `validate_automatic_features.py` and
`select_for_audit.py`. Tests assert that missing values are accepted only with an
explicit failure flag, fabricated scores are rejected, and all methods receive
the identical seeded failure subset.
