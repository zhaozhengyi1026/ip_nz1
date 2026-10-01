# Exploratory failure-case review protocol v1

Status: frozen after formal-test label reveal. This review is explicitly
exploratory and cannot alter the preregistered E1--E4 results, thresholds,
selection rule, or primary claims.

## Purpose

The formal analysis established that holistic agreement contains many large
errors and that the frozen combined selector does not outperform discrepancy.
This review asks what visible or prompt-level phenomena occur in those errors.
It is for mechanism interpretation and future method design, not confirmatory
hypothesis testing.

## Fixed sample

Create an 80-image review set with 20 images from each mutually exclusive
stratum below. Definitions use the already frozen primary threshold
`absolute_error > 0.25`, agreement threshold `disagreement <= 0.10`, and the
frozen overall 10% selections.

1. `common_error_missed_by_disagreement`: both holistic judges are wrong by
   more than 0.25 in the same direction, they agree within 0.10, and the image
   is not selected by disagreement@10%.
2. `disagreement_true_positive`: a significant error selected by
   disagreement@10%, excluding stratum 1.
3. `discrepancy_unique_true_positive`: a significant error selected by
   discrepancy@10% but not by combined@10% or disagreement@10%.
4. `discrepancy_false_positive`: selected by discrepancy@10% but not a
   significant error, excluding all earlier strata.

Within each stratum, rank candidates by SHA-256 of
`"6910|<stratum>|<sample_id>"` and take the first 20. This makes case choice
deterministic and prevents visual cherry-picking. If a stratum has fewer than
20 candidates, take all candidates and report the shortfall; do not substitute
from another stratum. Preserve both seen-generator and held-out membership as
metadata, but do not rebalance after observing cases.

The generated manifest and completed annotations are row-level post-reveal
artifacts. Their filenames must contain `hidden_labels` and remain ignored by
Git. Only aggregate category counts and short, non-identifying case summaries
may be committed.

## Review interface and blinding order

For each image, show the prompt and image first. The reviewer completes the
visual taxonomy before seeing model scores, the human audit score, stratum, or
selection membership. A second panel may then reveal those values for a short
mechanistic note. This order reduces hindsight-driven category assignment.

Build the local interface with:

```text
python scripts/build_failure_review_ui.py \
  --review research/artifacts/evalmuse_test_2600_failure_review_hidden_labels.csv \
  --image-root data/evalmuse_test_2600/images \
  --output research/artifacts/evalmuse_test_2600_failure_review_hidden_labels.html \
  --receipt research/artifacts/evalmuse_test_2600_failure_review_ui_receipt.json
```

Open the generated HTML locally in a browser. It validates the required blind
fields before removing the evidence seal, stores progress only in browser
local storage, and exports a `hidden_labels` annotation CSV. Do not open the
raw review manifest during the blind pass because it necessarily contains the
scores used by the second panel.

## Fixed taxonomy

Choose one primary category and zero or more secondary categories:

- `no_clear_failure`: the image reasonably satisfies the prompt and the reviewer sees no clear error; secondary categories must be empty and severity, locality, and pixel verifiability are recorded as `not_applicable`;
- `count_or_cardinality`: wrong number of entities or repeated objects;
- `attribute_binding`: attribute attached to the wrong entity;
- `spatial_relation`: incorrect relative position, containment, or direction;
- `action_or_interaction`: requested action or entity interaction is absent or wrong;
- `negation_or_exclusion`: forbidden content is present or requested absence fails;
- `text_or_symbol`: rendered text, number, logo, sign, or symbol is wrong;
- `fine_grained_entity`: incorrect species, object subtype, identity, or part;
- `global_scene`: broad scene or subject mismatch;
- `style_or_rendering`: requested medium, style, lighting, or rendering property fails;
- `prompt_ambiguity`: the prompt reasonably admits the produced interpretation;
- `other`: none of the fixed categories fits, with a required note.

Also record `severity` (`minor`, `material`, `catastrophic`), `locality`
(`local`, `distributed`, `global`), and whether the failure is clearly
pixel-verifiable (`yes`, `no`, `uncertain`).

After the blind visual judgment is locked and the benchmark reference score is
revealed, separately record `reference_score_questionable` (`yes`, `no`, or
`uncertain`). This is not a visual failure category because the reviewer cannot
assess the reference score before reveal.

## Reliability and reporting

The preferred review uses two independent reviewers. Report raw agreement and
Cohen's kappa for the primary category and weighted kappa for severity before
adjudication. If only one reviewer is available, state that limitation and do
not report reliability. Resolve disagreements only after the independent pass,
retaining both original annotations.

Report counts and percentages by stratum and, descriptively, by seen versus
held-out pool. Do not run an unrestricted search for significant category
differences. Any later statistical comparison or taxonomy change must be
versioned as a new exploratory analysis.

After annotation export, validate and summarize one reviewer with:

```text
python scripts/summarize_failure_review.py \
  --reference research/artifacts/evalmuse_test_2600_failure_review_hidden_labels.csv \
  --annotations research/artifacts/failure_review_annotations_hidden_labels.csv \
  --output research/artifacts/evalmuse_test_2600_failure_review_summary.json
```

Pass two annotation files after `--annotations` to additionally compute raw
agreement, Cohen's kappa for the primary category, and linearly weighted kappa
for severity. The command refuses incomplete coverage, duplicate or extra IDs,
changed frozen metadata, mixed reviewer IDs, and values outside the fixed
taxonomy. Its JSON output is aggregate and contains no sample IDs or notes.
