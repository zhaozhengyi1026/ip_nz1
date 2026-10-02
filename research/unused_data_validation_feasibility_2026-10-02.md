# Unused-metadata validation feasibility

2026-10-02. Actual execution of `audit_unused_prompt_candidates.py`, using only
label-free manifest columns. No labels/images/model outputs were read in this
inventory; no inference or new split was started.

The full manifest contains2991 prompt groups. The union of the original3000-row
experiment, replacement400 development, pilot400 and smoke10 manifests contains
2604groups. Thus387groups are outside this explicitly named used-manifest union.
Seven groups fail the conservative text diagnostic against that union, leaving
380groups with4817image rows, including110Dreamina rows.

Diagnostic: joint-fit char_wb TF-IDF ngrams3–5 cosine; remove candidates with
maximum similarity≥0.9 or whitespace/case equivalence, preserving symbols.
This is a feasibility rule, not semantic isolation. Different reference corpora
change TF-IDF weights; these scores are not interchangeable with the earlier
400-vs2000 audit. Candidate-to-candidate similarity was not checked because no
development/test assignment was made.

## What these counts permit and do not permit

- There is enough image volume for a new2000–4000-image supplement, but only
 380independent prompt groups and110available Dreamina images after screening.
 Increasing images per prompt does not create independent prompt evidence.
- The earlier full raw-label source was already audited. Outside the named
 manifests is not proof of no historical exposure, no model training exposure
 or never-seen human labels. A new protocol must describe that history honestly.
- Keeping original frozen maps/rules and collecting new scores could test a
 fixed pipeline on metadata-unused groups, without refitting on those labels.
 Such a study would remain a separately declared follow-up, not a repair of
 the original test or a new label-blind confirmatory claim by retroactive naming.
- Reliable semantic isolation would require reviewing cross-pool similar prompt
 candidates and defining grouping before inference/selection/label evaluation.
 A purely lexical cutoff cannot certify the original plan's full requirement.
- The smaller Dreamina pool limits event counts and bootstrap precision. No
 unseen-generator gain or power is assumed from the image count alone.

## Decision at this checkpoint

Do not start costly inference merely to replace an unfavorable result or claim
completion. Preserve original results and their isolation limitation. This
inventory supports planning a separate, explicitly scoped validation only after
its grouping, sample budget, objective and exposure statement are fixed. No new
GPU requirement is asserted yet. The plan's original isolation requirement
remains unmet, and the project is not marked complete.

Source hashes and all candidate counts/diagnostic flags are recorded in
`artifacts/unused_prompt_candidate_inventory.json`; it contains no human scores.
