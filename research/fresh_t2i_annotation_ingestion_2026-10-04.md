# New human export ingestion boundary

Run only after a reviewer intentionally supplies their export. Do not search for or ingest browser test downloads as human data. Current automated checks use synthetic fixtures, not human answers.

Example (store private reports in the workspace Temp folder):

```powershell
Temp/analysis-cpu-venv-20261003/Scripts/python.exe scripts/check_fresh_t2i_annotations.py --annotations PATH_TO_SUPPLIED_CSV --review Temp/fresh-t2i-blind-assets-20261004/review --output Temp/fresh-review-human-completeness.json
```

The checker validates dataset/rubric identity, the complete expected image/criterion grid, one nonempty reviewer, English answer values and any recorded UTC timestamps. It rejects the known browser test reviewer IDs. Every exported row must exist even if its answer is blank; truncated exports and duplicate rows fail rather than changing the denominator.

Yes/No/Uncertain/blank remain separate. A fully answered image has descriptive satisfaction bounds [Yes/K, (Yes+Uncertain)/K]. These are uncertainty bounds, not sampling confidence intervals. A partially answered image gets no completed-image satisfaction score. Missing legacy timestamps remain missing; the checker never invents them. The output contains reviewer identifiers and answers, so it remains private.

This completeness step reads neither machine scores nor model identities. It does not decide who is correct, measure agreement, or create a model ranking. Reviewers' independent exports must be retained separately before any adjudication. Only after freezing those raw files may a separate analysis join the private mapping and machine predictions, using the previously fixed 12-prompt paired design and complete uncertainty reporting.

Raw new annotation CSV, default JSON backup names and private identity maps are git-ignored as a precaution. This does not replace careful selective git staging or prevent a deliberately named private report from being committed.

## 2026-10-05 descriptive-summary implementation

After intentionally supplied raw exports are frozen and completeness checked,
`summarize_fresh_human_panel.py` implements the existing image-equal-weight
human summary. Supply `--annotations`, `--review`, `--mapping` (the private
identity map outside review), and a new `--output` path under the task's Temp
directory. Its output contains reviewer identity and image answers, so keep it
private. The script refuses output overwrite and records input SHA-256 values.

It reports both generators, all six categories and all twelve prompt pairs;
uncertain answers remain satisfaction bounds, not zero scores or confidence
intervals. Any group containing unanswered images has no complete mean or
paired bound. Two seeds are averaged inside the prompt, not counted as extra
independent prompts. No VLM evidence is read and no model ranking or
inter-reviewer agreement is inferred. Mapping membership is checked but a
plausible incorrectly attributed map is not magically certified by this grid;
retain the original generation/asset receipts as provenance.

Four synthetic tests passed: all-Yes, uncertain/missing separation, duplicate
mapping rejection, and image rather than requirement-count weighting. No real
human summary has been run because no fresh-panel export has been supplied.
Machine/human joining and paired statistical inference remain separate work;
this descriptive implementation is not an independent human result.

16:47 update: optional repeated `--judge-run` now joins pinned Qwen3.8/Gemma4
score directories after human input validation. It verifies receipt model/revision,
rubric and complete score grid, then reports per-image and per-prompt/channel
mismatch only on certain human Yes/No answers with defined machine probability.
The frozen >=0.5 threshold includes ties as Yes. Low mass and malformed generated
text remain reported, not excluded after observing answers. Uncertain, blank,
undefined probabilities and comparable denominators are separate. These are
descriptive differences from a reviewer, not certified machine errors or calibrated
probabilities. Statistical paired inference and inter-reviewer analysis are still
not implemented or claimed. Five synthetic tests passed; no real join was run.
