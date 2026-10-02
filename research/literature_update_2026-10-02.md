# Literature refresh after completed supplements

Search date2026-10-02. Post-result claim delimitation, not experimental tuning.
Queries: `text to image evaluator audit budget human disagreement holistic atomic
errors`, `site:arxiv.org 2609.22512`, and `site:arxiv.org text image judge auditing
correlated errors human budget`. General search results were screened, with
claims below restricted to primary arXiv records. This is not exhaustive novelty
proof, and two newly surfaced neighbors require full-text/method review.

## Rechecked closest previously audited neighbor

[Agreement Overstates Evidence](https://arxiv.org/abs/2609.22512): record still
lists v1, submitted18September2026. Its abstract explicitly studies dependent
judge errors and trusted-example-based voting selection. The existing September30
fuller comparison remains relevant; nothing here supports claiming first discovery
of shared judge error or unsafe consensus. This refresh checks version metadata,
not independent reproduction of its results.

## Newly surfaced neighboring objectives — pending full-text comparison

[One Human, N Agents](https://arxiv.org/abs/2607.28317), Zavattari, Tommasi and
Prencipe, v1 submitted30July2026. The authors study budgeted audit allocation
under miscalibrated, correlated confidence, using a copula model and recorded LLM
agent traces. This is a close objective-level neighbor: budgeted error inspection
and cross-family dependence cannot be claimed as new. The abstract does not
establish whether its implementation covers our particular T2I score/atomic
discrepancy/heldout-generator protocol; full text is required before making a
negative coverage claim. Our response-entropy gate must not be presented as a
new theory of confidence-ranked audit failure.

[Auditing and Repairing LLM-as-Judge Failures in a Production Text-to-SQL
Pipeline](https://arxiv.org/abs/2609.30290), Liu, Wu and Fang. The abstract reports
human-reference audits of deployed judges, disagreement-enriched and uniform
spot checks, replacement judges and ensemble routing. This narrows any broad
claim of first disagreement-based judge audit or cost-aware judge repair.
Text-to-SQL is its stated setting; absent T2I details in an abstract is not proof
that all relevant acquisition comparisons are absent from the full paper.
Search-index date fields were inconsistent, so this note does not infer its
exact initial publication date from the search snippet.

## Consequence for this project

Retain the narrow empirical claim: existing T2I human alignment references,
fixed5/10/20% label-access budgets, prompt-group-ID-disjoint generator holdout
with a disclosed cross-split near-duplicate gap, comparison
of holistic disagreement and holistic–atomic discrepancy, and a disclosed
combined-selector negative result. Completed post-reveal controls add measured
cost and wording/backend/calibration sensitivities, not prereveal novelty.
No new winning method or generic human-oversight guarantee follows.

Subsequent inspection completed both new neighbors' main methods and relevant
appendices and checked the linked SQL source at ad81b6afb66d5523218e95edfb8c54af47b21a21.
The bounded task/signal/budget/split/cost/transfer comparison and implementation
limitations are recorded in `direct_neighbor_methods_2026-10-02.md`; manuscript
references21/22 reflect this update. No SQL experiment was reproduced; no code
link was found in the inspected One Human HTML, not proof that none exists.
Repeat search immediately before actual submission if it occurs later. This is
not exhaustive submission-time novelty clearance.
