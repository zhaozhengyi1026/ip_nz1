# New audit neighbors: methods-level comparison

2026-10-02. Primary full-text method/appendix inspection; no experiment retuning.

| Field | One Human, N Agents | Production Text-to-SQL judge audit | This project |
| --- | --- | --- | --- |
| Unit | Persistent-agent output per round | Question–SQL judgment | Single generated image/prompt score |
| Acquisition | Verbal confidence, random, round-robin, Bayesian transfer | Stratified flags/random; judge disagreements; unanimity routing | Disagreement, complexity, atomic-only, discrepancy, combined |
| Human budget | Limited audits across repeated rounds | Enriched calibration, random check, disagreement adjudication; approximately10% routing | Fixed5/10/20% aggregate-label access |
| Objective | Undetected binary errors | Human agreement and retained coverage | Large-score-error recall and captured continuous error mass |
| Data/transfer | GSM8K/HotpotQA traces plus simulations | SynCA, BIRD, Spider | Prompt-group-ID-disjoint EvalMuse with disclosed near-duplicate gap; Dreamina holdout |
| Cost | Audit budget foregrounded | Deployment cost and human routing | Recorded generation/visual costs, extra holistic controls |

[One Human, N Agents](https://arxiv.org/html/2607.28317v1), §§3–6 and appendix:
confidence-ranked inspection is not a new audit concept. Sequential transfer
exploits persistent error profiles; it is not our one-shot fixed-pool selector.
The inspected protocol does not implement T2I holistic–atomic score acquisition.
This is a methods-level distinction, not a claim that budgeted audit is novel.

[Text-to-SQL audit](https://arxiv.org/html/2609.30290v1), §§4–8, appendicesJ/K:
disagreement adjudication and approximately10% human routing are explicit, so
the earlier abstract-only uncertainty is resolved. Routing evaluates retained
agreement, not fixed-pool T2I continuous-score error recall. Its calibration means
human agreement rather than our fitted score mapping. Generic judge auditing,
disagreement-guided human review and cost-aware repair are not new contributions.

Implementation boundary: its linked
[repository](https://github.com/JamesL404/synca-audit) is reachable by Git;
`ls-remote HEAD` returned `ad81b6afb66d5523218e95edfb8c54af47b21a21`.
The browser's subsequent page request failed. Source-code inspection/reproduction
has not yet been completed; do not infer implementation behavior from reachability.
No code link was identified in the inspected One Human HTML. This does not prove
that no implementation exists elsewhere.

Conclusion: these objectives overlap substantially at the generic audit level.
The remaining project contribution is the bounded T2I measurement protocol and
its positive/negative empirical findings, not a new broad oversight algorithm.
No direct implementation of our entire protocol was observed in the inspected
methods; this is not an exhaustive non-duplication proof.

## Subsequent source inspection

Cloned the author repository into workspace Temp; verified HEAD
`ad81b6afb66d5523218e95edfb8c54af47b21a21`. Read README, preregistration,
`build_stratum.py`, `build_active_sample_packet.py`, `four_judge_ensemble.py`
and the learned-router interface. Source confirms flagged-plus-random strata,
seed42 disagreement adjudication, and unanimity-selected automatic decisions.
Ensemble metrics are computed on retained cases, not our full-pool score-error
acquisition objective. The checked files do not implement T2I atomic questions.
[Source repository](https://github.com/JamesL404/synca-audit).

Its input datasets are deferred, and scripts contain author-workspace paths.
No scripts were imported or executed: some read inputs or create outputs at
module scope. No API/model requests were made. This is bounded source inspection,
not reproduction of headline numbers or proof of repository-wide absence.
The preregistration's parity language must not be copied: our zero-crossing
intervals remain inconclusive, not equivalence evidence.
