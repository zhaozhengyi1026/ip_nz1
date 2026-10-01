# Exploratory protocol v2: answer-format amendment

Date: 2026-10-01. This amendment supersedes only the alternative holistic
template in v1. All remaining design rules in
`exploratory_compute_robustness_protocol_v1.md` continue to apply.

Canary 627766 completed successfully but Gemma often generated an introduction
rather than a binary answer. Its minimum Yes/No mass was 1.93e-6 on development
and 1.42e-5 on test. This is an output-format diagnostic, not a label-relative
performance result. The following replacement is fixed before the second run:

> Does this image satisfy the complete description below, including the
> described objects, their counts, attributes, actions, and relationships?
> Include requested text and style when present. Description: {prompt}
> Answer with exactly one word: Yes or No. Do not provide an explanation,
> introduction, or formatting. Your first word must be Yes or No.

Use the same deterministic canary sample rule and both model families. Report
repeat and batch differences, raw decoded output, and answer probability mass.
Inspect every non-binary first word. Use mass <0.5 as a diagnostic flag,
not as a retrospectively tuned error threshold. Production is not cleared just
because process exits are zero.

Gemma atomic questions keep their existing template in this run. Its previous
test output included an abstention with answer mass 0.00768. Before production,
explicitly define and implement availability for abstentions and low answer
mass; preserve the observed absence rather than interpreting it as a failed
visual condition. Any rule must be shared by compared routes and be recorded
before production selection. This amendment does not yet clear that gate.

## Availability rule fixed before production

For exploratory atomic backend comparisons, a question is unavailable if its
Yes/No probability mass is below 0.5 or its stripped generated text does not
begin with the whole word Yes or No (case insensitive). A sample with any
unavailable valid question has no usable atomic aggregate for this comparison;
do not average the remaining subset, impute a failure score, or reinterpret an
abstention as No. Apply this rule to both existing Qwen and new Gemma outputs.
For a paired backend comparison, take the union of unavailable samples and use
the original disagreement fallback for both routes on those samples. Preserve
the formal analysis separately, and report each backend's unavailable count,
union count, and rank/metric sensitivity on the common-available subset.

The threshold is an answer-format diagnostic chosen without human-error tuning.
Report sensitivity of unavailable counts at 0.1 and 0.9; the primary fallback
threshold remains 0.5. This is a deliberately conservative full-question-set
availability definition, whose selection consequences must be reported.
