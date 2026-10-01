# Final reproducibility and leakage audit — 2026-10-01

## Scope

This audit starts from the pushed GitHub `main` branch rather than the working
directory. A fresh clone at commit `bc25692` was created under the repository's
ignored `Temp/` directory. No SuperPOD access, VPN, row-level human labels, or
raw images were supplied to the clone.

## Clean-clone tests

- Test discovery: 114 tests
- Passed: 111
- Skipped: 3
- Failed: 0

The three skips are explicit private-input integration tests: local blind-review
HTML construction requires the ignored review manifest and images; exploratory
oracle and case-selection integration require the ignored revealed human-label
file. In the source workspace, where these authorized private inputs exist, all
114/114 tests pass.

## Deterministic aggregate rebuild

The clean clone regenerated four publication tables and three figures using
tracked aggregate inputs only. Every rebuilt SHA-256 exactly matched the
tracked artifact:

| Artifact | SHA-256 |
|---|---|
| `evalmuse_test_2600_selection_results.csv` | `fd8164afad1533a2e73aec932482536f370d8229e3aa800bff27683e925637b1` |
| `evalmuse_test_2600_threshold_sensitivity.csv` | `7ea5efce42624adc4ed7ec6aba9879e051091841a880b7e1baa1728c33efc674` |
| `evalmuse_test_2600_bootstrap_contrasts.csv` | `5156c7e6f4224ef9fd205aebb91545151e4d45602cf4b9d6c9c499d443da35ef` |
| `evalmuse_test_2600_generator_error_structure.csv` | `924f35e8b9d5b0f95beb83be5e1942702294f313d9df88c23c8941ed07848132` |
| `formal_budget_curves.png` | `0c562597afaf74891e706972df18616aa448bdee13528df25ef6a52e8c499c3c` |
| `agreement_errors_by_generator.png` | `56c2ca873c1d29a7c2e47a75b241174a19181a77b6324c8404df5179a59a6896` |
| `failure_review_by_stratum.png` | `b3ab9841b80de80cc603c66e8426a449f5237c564e6fef9729d7ded952daae2b` |

## Private annotation integrity

The downloaded annotation export and its archived private copy have identical
SHA-256:

`94fefbde8c5723c62a8a24de40dedcd624436ad43ba18c914e798d4468d41271`

The tracked aggregate-only summary SHA-256 is:

`fef555ef21386fe276a801105b724e218e5057b6f589eae8cd3634820c6542a9`

## Leakage and worktree checks

- The fresh clone was clean after testing and rebuilding under ignored `Temp/`.
- `git ls-files` contains no `hidden_labels` file and no
  `failure_review_annotations` file.
- Label-free manifests and automatic feature rows remain tracked by design;
  they contain no revealed human score.
- `.gitignore` explicitly excludes both the original annotation export and the
  archived private annotation copy.
- The user-deleted Proposal PDF remains an unrelated unstaged deletion in the
  source workspace and was not included in any project commit.

## Result

The public aggregate reporting layer is reproducible from a clean clone, the
private-input integration boundary is explicit, and no row-level human-review
annotation is tracked. This closes the final aggregate reproducibility and
leakage audit for the current experiment snapshot.

