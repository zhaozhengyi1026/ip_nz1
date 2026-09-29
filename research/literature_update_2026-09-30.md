# Literature update: post-result novelty audit

Search date: 2026-09-30. This update supplements, rather than rewrites,
`phase1_direct_neighbors.md`. It was conducted after the formal result and is
therefore used only to delimit claims, not to change the frozen experiment.

## Highest-risk new neighbor

### Agreement Overstates Evidence: Error Dependence in LLM Judge Consensus

Hossain, Yousefi, and Lim, arXiv:2609.22512, submitted 2026-09-18.
[Paper](https://arxiv.org/abs/2609.22512) ·
[HTML](https://arxiv.org/html/2609.22512)

The paper directly establishes that agreement among LLM judges can overstate
evidence when errors are correlated. It measures error-correlation structure
for banks of open and frontier language-model judges, estimates effective
ensemble size, studies global co-failure and vulnerable-subgroup failure, and
uses a small trusted set to choose among majority voting and dependence-aware
filters. Its main setting is pairwise text-response preference evaluation, with
ten logical judges in the main bank and human-labelled preference datasets.

This is now the closest conceptual neighbor and rules out the following claims:

- first identification of shared or correlated judge errors;
- first demonstration that consensus can be misleading;
- first use of a small trusted set to react to judge dependence;
- first fixed-retention filtering method motivated by correlated judge errors.

The remaining distinction is narrower. The present project audits continuous
single-image T2I alignment scores, asks which *items to send to humans* under a
5/10/20% audit budget, evaluates high-error recall and captured error mass, and
tests a holistic--atomic discrepancy signal on a generator holdout. Hossain et
al. instead rank the reliability of multi-judge preference consensus and retain
decisions; they do not report T2I image auditing, holistic--atomic
inconsistency, or human-review error Recall@B. This distinction is factual, not
a broad novelty claim.

## Additional 2026 neighbors

### When the Judge Changes, So Does the Measurement

Yang, Hou, and Yang, arXiv:2607.08535, submitted 2026-07-09.
[Paper](https://arxiv.org/abs/2607.08535)

This work frames evaluator replacement as a measurement-validity problem and
reports that repeated-sample juries add little when errors are correlated. It
also recommends dataset slices, bias probes, error-dependence estimates, and
protocol audit trails. It further blocks any broad claim that this project is
the first evaluator-drift audit. Our immutable receipts, generator slices, and
selection-freeze trail are aligned with its reporting recommendations, but our
experiment concerns T2I item triage rather than judge-version replacement.

### VLM Judges Can Rank but Cannot Score

Kumar et al., arXiv:2604.25235v2, 2026.
[Paper](https://arxiv.org/abs/2604.25235)

This paper studies uncertainty in multimodal judge scores and identifies
ranking--scoring decoupling: ranking correlation can remain useful even when
absolute-score intervals are wide. That result is relevant to our observation
that discrepancy has useful ranking performance despite weak absolute-score
reliability. It does not evaluate T2I evaluator-error acquisition under a
fixed human budget. We should avoid interpreting our ranking result as proof
that the underlying automatic scores are well calibrated in every task.

### DefaultShift and Bias at the End of the Score

- Yin et al., *DefaultShift: Auditing Semantic Default Shift in Accelerated
  Text-to-Image Models*, arXiv:2608.21784.
  [Paper](https://arxiv.org/abs/2608.21784)
- Abdel Magid et al., *Bias at the End of the Score*, CVPR 2026 / arXiv:2604.13305.
  [Paper](https://arxiv.org/abs/2604.13305)

These works broaden the 2026 T2I audit landscape. DefaultShift performs a
paired, 1,000-image human audit of semantic-default changes in accelerated T2I
models; Bias at the End of the Score audits demographic bias in T2I reward
models. Neither targets per-item errors of alignment evaluators under a fixed
review budget, but together they make “first T2I audit” or “first audit of T2I
scoring models” indefensible.

## Revised defensible positioning after formal results

The formal study does **not** support the frozen combined selector over the
stronger discrepancy-only baseline. Combined minus discrepancy at the overall
10% budget is negative in recall, captured mass, and precision, with the recall
and mass intervals crossing zero. The contribution should therefore be framed
as an empirical audit result rather than a new winning algorithm:

1. a preregistered, leakage-controlled measurement of how frequently two
   cross-family T2I holistic judges agree while sharing large human-relative
   errors;
2. a fixed-budget comparison showing that holistic disagreement is a poor
   acquisition signal in this setting, while holistic--atomic discrepancy has
   a stronger point estimate but substantial construction cost;
3. a generator-holdout and prompt-cluster-bootstrap account of where that
   signal transfers and where uncertainty remains;
4. a fully logged negative result: the development-selected combined weight
   fails to improve on discrepancy alone.

The safe paper-level claim is dataset- and judge-specific. It must not say that
atomic evaluation universally solves benchmark drift, that agreement is always
unsafe, or that discrepancy is significantly superior to every baseline.

## Remaining search risk

This search substantially changes the novelty boundary but is not an
exhaustive proof of novelty. Before submission, repeat searches for
`T2I evaluator audit selection`, `multimodal judge shared errors`,
`human budget metric auditing`, and citations to arXiv:2609.22512. Any work
that combines multimodal/T2I judges, trusted labels, and per-item acquisition
would be a direct threat and must be compared at the objective and metric level.

