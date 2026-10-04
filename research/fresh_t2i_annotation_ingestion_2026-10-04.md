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
