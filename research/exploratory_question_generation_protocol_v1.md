# Question-generation wording supplement v1

Frozen design, 2026-10-02, before new question generation or visual inference.
Post-reveal exploratory; original formal questions, target and results remain immutable.

## Intervention and scope

Regenerate questions from the existing frozen source-grounded valid claims using
a new question-generation instruction. Preserve claim IDs, source spans, expected
answers and claim order; use the existing `validate_questions` validator without
relaxing coverage or failure handling. This changes the claim-to-question generation
stage, not only the visual answering wrapper. It does not test alternate claim
extraction, a different question family, or unconstrained semantic decomposition.
Do not describe this narrower intervention as full decomposition robustness.

Proposed exact generation instruction (to be stored verbatim with SHA-256):

> Write one standalone Yes/No visual question for each supplied claim, in order.
> Ask directly about its stated object, property, number, action, relationship,
> text or style. Retain all conditions and named entities from that one claim;
> add no condition from another claim. The intended answer must equal the supplied
> answer. For a No answer, ask about the positive proposition, not its negation.
> Use clear explicit nouns rather than pronouns. Return only a JSON object with
> key questions: an array of objects with exactly claim_id and question. Preserve
> every claim_id and generate exactly one question per claim. No markdown.

Generation uses the same fixed Qwen revision and deterministic decoding as the
original pipeline. No images or human labels enter generation. Existing prompt
groups with no valid generated claims remain unavailable rather than filled in.
Store complete generation text, validation outcomes, time and token counts.

## Gates and evaluation

First run the existing deterministic development/test canary prompt groups.
Audit source-to-question semantics and strict validator coverage without scoring
test labels; record identical-text proportion, omissions and invalid outputs.
Any amendment must be documented before production, not selected by error recall.
Full production may reuse frozen claims to avoid expensive redundant extraction.

For visual scoring use the original atomic answering wrapper and same model
revision, availability rules and expected-answer aggregation. Fit a new isotonic
map only on available development400 samples. Compare against the original
development isotonic map, retaining the unchanged original holistic target.
Primary paired union-unavailable fallback, identity calibration and common-available
sensitivities use all/seen/heldout, 5/10/20% budgets, >0.25 error, <=0.10 agreement,
2000 prompt-cluster bootstrap replicates with seed6910. Freeze selections before
new label evaluation. Independently reconstruct maps, question identity, scores
and rankings. Report actual generation plus visual costs, including failures.

This document is a pending experiment design, not evidence of completion.
