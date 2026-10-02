# Supplement clean-checkout audit — 2026-10-02

Fresh GitHub clone at `a11f7a05b693ae6948a32c01d66b83bab90b6a20`, under
`Temp/repro-supplement-a11f7a0`. No images, private human labels or production
Temp artifacts were copied into the clone. All cache/test output stays under
the repository Temp directory.

`python -m unittest discover -s tests -q`:174 discovered,171 passed,3 explicit
private-input skips,0 failures. This audits the recorded revision, not future edits.

`python scripts/plot_resource_template_cost.py --output-dir Temp/public-plot-rebuild`
successfully rebuilt15 cost-effect points using only committed aggregate inputs.
PNG SHA-256 is `f670b5a65a2ece7eb650dc163d1e6037fe405950f9e1cde775e63bfdf7eb96a8`,
identical to the committed PNG and both prior local rebuilds. New deterministic
SVG SHA-256 is `5dbeaf1b29152e41cf25fd90d72d55501f8c6bcf17f54177023439059d052cd8`,
identical to both local deterministic rebuilds, not asserted identical to the
historical SVG with random IDs. The plot's source receipt hashes actual checkout
bytes (LF checkout versus CRLF local CSV can have different raw hashes).

This establishes public-test and figure rebuildability only. Private selection
freezes, raw model outputs, development maps and new question-generation metrics
cannot be reconstructed from public aggregate inputs alone. Their separate
local provenance verifiers remain necessary; no end-to-end public reproduction
claim is made. Production629825 is still running and is not covered by this
completed-results audit.
