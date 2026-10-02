# Four published-figure rebuild audit

Executed from source revision aa7fe69 on2026-10-02, using fresh workspace
`Temp/four-figure-audit-aa7fe69`; no published file was overwritten. New verifier
`scripts/verify_published_figure_rebuilds.py` runs all three existing plotters,
compares actual published/rebuilt PNG bytes, writes a receipt and rejects mismatch.

| Figure | Rebuilt and published SHA256 |
|---|---|
| formal_budget_curves.png | 0c562597afaf74891e706972df18616aa448bdee13528df25ef6a52e8c499c3c |
| agreement_errors_by_generator.png | 56c2ca873c1d29a7c2e47a75b241174a19181a77b6324c8404df5179a59a6896 |
| failure_review_by_stratum.png | b3ab9841b80de80cc603c66e8426a449f5237c564e6fef9729d7ded952daae2b |
| exploratory_resource_cost_effect.png | f670b5a65a2ece7eb650dc163d1e6037fe405950f9e1cde775e63bfdf7eb96a8 |

All four PNGs are byte-identical. Current deterministic resource SVG hash is
5dbeaf1b29152e41cf25fd90d72d55501f8c6bcf17f54177023439059d052cd8;
the historical published SVG used random IDs and is not asserted byte-identical.

The formal budget curve and resource cost figure were also visually inspected.
No label clipping/overlap was observed in those two images. The former shows
point estimates, not CI bands; uncertainty remains in tables/artifacts. The latter
explicitly states its post-reveal status and excludes shared holistic, loading
and question generation; it is not exact matched compute. The other two PNGs
were hash-compared, not newly visually inspected in this audit.

This proves current plotting consistency from public aggregates on this local
software stack, not independent raw-score verification, private-input analysis,
GPU reproduction, prospective prompt isolation or research completion.
