# When T2I Judges Agree and Are Wrong: Budgeted Human Auditing of Shared Evaluator Errors

Zhengyi Zhao

Supervisor review draft — 2026-10-05

## Abstract

Automatic text-to-image judges can agree while assigning scores that differ
substantially from human references. We study which images to inspect under a
fixed human review budget. Two calibrated holistic judges define a fixed score
to audit; disagreement between them and discrepancy between holistic and atomic
evaluation supply acquisition signals. On 2,600 EvalMuse images, discrepancy
recalls 15.44% of large errors at a 10% review budget, compared with 10.96% for
disagreement and 13.20% for their development-selected combination. The
combination does not establish an increment over its strongest component.
Post-reveal studies preserve this uncertainty, and a cached-cost comparison
does not establish an improvement on both primary outcomes. A 384-image
external development pilot reverses the discrepancy-versus-disagreement point
ordering and measures unfavorable from-zero atomic acquisition costs. Human
case reviews expose shared omissions and reference ambiguity. Together, these
results identify the conditions and limitations of atomic discrepancy as an
audit signal. Prospective near-prompt isolation remains a limitation of the
original study, and independent external reserve confirmation was not executed.

## 1. Research question and related work

With enough automatic scores to evaluate every image but enough human budget to
inspect only a fraction, which images should receive review? Our objective is
to discover errors in a fixed evaluator score. The score, reference construct,
error threshold and budget remain common to every acquisition method.

TIFA and DSG already use prompt-derived questions to evaluate image content
[1,2]. VQAScore and GenAI-Bench provide holistic evaluation and human-reference
resources [3,4]. GenEval 2 develops atomic evaluation for a changing generation
landscape [5]. These works motivate the signals and controls; atomic questions,
their aggregation and the observation that judges make mistakes are established
ideas. Active Testing addresses limited-label model evaluation and selection
bias [6]; our endpoints measure error discovery in a fixed pool. Work on judge
error dependence also cautions against treating consensus as independent
evidence [7]. The contribution here is an empirical test of acquisition value,
strong-component comparisons and the deployment boundaries of that value.

## 2. Audit task and experimental design

For image–prompt pair \(i\), let \(y_i\in[0,1]\) be the normalized human overall
alignment reference and \(s_{1i},s_{2i}\) the calibrated holistic scores. We fix
\(q_i=(s_{1i}+s_{2i})/2\), absolute error \(e_i=|q_i-y_i|\), and large-error
indicator \(E_i=1[e_i>0.25]\). Disagreement is
\(D_i=|s_{1i}-s_{2i}|\). Agreement means \(D_i\le0.10\). A shared error additionally
requires both judges to differ from the reference by more than 0.25 in the same
direction. The term large error refers to this magnitude threshold.

Prompt-only atomic questions are reused across images sharing a prompt. An
atomic mean \(a_i\) is mapped by development-fitted calibration \(g\), giving
discrepancy \(L_i=|q_i-g(a_i)|\). The two primary endpoints for a selected set
\(S_B\) are

\[
\mathrm{Recall@B}=\frac{\sum_{i\in S_B}E_i}{\sum_iE_i},\qquad
\mathrm{Mass@B}=\frac{\sum_{i\in S_B}e_i}{\sum_i e_i}.
\]

Mass includes differences below the large-error threshold. Budgets are 5%, 10%
and 20%, with 10% primary. Budget refers to access to existing aggregate human
labels; development labels and new case reviews are accounted for separately.

### 2.1 Original formal study

EvalMuse [8] supplies human overall alignment scores. Calibration and rule
selection use 400 development images. The formal pool has 2,600 images,
including 600 Dreamina images from a generator absent from development.
Qwen3-VL-8B-Instruct and Gemma-3-12B-IT supply the holistic channels;
Qwen3-VL supplies the atomic backend. Scores, models, acquisition rules and
selection IDs were frozen before the formal label reveal.

Five deterministic selectors compare disagreement, question-count complexity,
atomic low alignment, discrepancy and their combination, alongside 100 random
seeds. The original combination uses weight 0.25 on disagreement and 0.75 on
discrepancy. The primary inferential comparison is combination minus
discrepancy, using 2,000 paired prompt-group bootstrap replicates. Original
random sampling varies the atomic-available stratum; unavailable rows receive
a common fixed proportional allocation. A later whole-pool uniform supplement
is reported separately in the technical evidence.

The original split separates prompt-group IDs, but a later text audit found ten
highly similar cross-split pairs affecting nine test groups, including a
whitespace/case-equivalent pair. Retrospective exclusions retain the observed
ordering without restoring prospective near-prompt isolation. This limits
interpretation of all results derived from the original calibration.

### 2.2 Selector versions and post-reveal evidence

| Version | Combined score and missingness | Status |
|---|---|---|
| Original plan | Development-reference percentile weighting | Planned definition; differs from the implemented formal rule |
| Original implementation | Within-pool available-stratum percentiles; shared proportional failure slots | Frozen formal rule and its later diagnostic reuse |
| Cached/external supplement | Raw calibrated \(0.25D+0.75L\); unavailable or unacquired L falls back to D; global ranking | Separately frozen post-reveal designs |

Retaining the weight does not make these rules identical. A separate 2,600-image
fixed-pipeline follow-up uses lexical components and unchanged calibration, but
was designed after original results and source-reference exposure. Further
post-reveal studies compare newer judges, templates, calibration and acquisition
costs. Their full configurations, failures and uncertainty are retained in the
technical supplement.

For external development, a GenAI-Bench component split reserves 1,278 prompts
and assigns 322 to development. The fixed pilot uses 64 development prompts
and six generators, totaling 384 images. References average three 1–5 ratings
and map them by \((\mathrm{mean}-1)/4\). Original calibration and Q are reused.
Reserve rating values remain unparsed. This tests external deployment of the
existing signal; it supplies development evidence.

## 3. Results

### 3.1 Original signal value and strongest-component comparison

The original pool contains 803 large errors. Its agreement region includes
78.3% of images and 79.2% of large errors; 523 errors meet the stricter shared
error definition. These observations quantify the risk carried by agreement
in this pool. Since agreement is part of the shared-error definition, poor
coverage by high-disagreement selection also has a mechanical component.

At a 10% review budget, the original and external point estimates are:

| Pool | Selector | Error recall (%) | Captured error mass (%) |
|---|---|---:|---:|
| Original EvalMuse | D | 10.96 | 10.68 |
| Original EvalMuse | L | 15.44 | 12.59 |
| Original EvalMuse | Combined | 13.20 | 11.76 |
| External GenAI development | D | 16.19 | 13.16 |
| External GenAI development | L | 3.81 | 9.62 |
| External GenAI development | Combined atomic | 5.71 | 9.97 |

The original discrepancy signal has useful point estimates, while the proposed
combination does not establish an increment over it. At a less stringent error
threshold of 0.125, discrepancy recall falls slightly below disagreement,
underscoring dependence on the audit objective. The 600-image holdout has the
same primary point ordering, with uncertainty that limits a transfer claim.

![Original acquisition results across the fixed budgets.](figures/formal_budget_curves.png)

### 3.2 Comparisons across designs

The following differences are percentage points. Each interval is a pointwise
95% paired cluster-bootstrap interval. Designs use their recorded cluster
units; exploratory intervals have no simultaneous multiplicity guarantee.

| Design | Comparison | Recall difference [95% interval] | Mass difference [95% interval] |
|---|---|---:|---:|
| Original formal | Combined minus L | -2.24 [-4.54, 0.13] | -0.82 [-2.40, 0.84] |
| Fixed-pipeline follow-up | Combined minus L | -0.13 [-2.59, 2.17] | 0.12 [-1.80, 2.07] |
| Cached acquisition | Combined atomic minus combined extra | 3.74 [0.71, 6.93] | 1.97 [-0.10, 4.01] |
| Cached component diagnostic | Combined atomic minus L | 0.00 [-1.23, 1.26] | 0.12 [-0.69, 0.96] |
| External development | L minus D | -12.38 [-26.37, 0.00] | -3.54 [-13.31, 4.59] |

The follow-up contains 765 large errors; discrepancy captures 103 and the
combination 102 with 260 review slots. For cached acquisition, the fixed
exploratory setting compares the atomic and extra-holistic combinations under
a 791.97-second acquisition-component cap. The recall contrast is positive,
but the mass interval crosses zero. The same-cost atomic component and its
combination both find 115 errors. Cached holdout intervals cross zero on both
primary endpoints. Consequently, that contrast does not establish combined
superiority, a two-endpoint gain or external transfer. Intervals crossing zero
also do not establish equivalence.

### 3.3 External deployment and cost

The external pool has 105 large reference-relative errors. With 38 review slots,
D, L, extra-judge discrepancy, combined atomic and combined extra capture
17, 4, 6, 6 and 5 errors. D has the highest point estimates on both primary
metrics at all three budgets. Reusing the original percentile selector gives
18, 5 and 3 for D, L and combination at the same 38 slots, so changing selector
definitions does not restore combination value in this diagnostic.

The same-input deployment records all five stages, including failed generation
attempts. Generation succeeds structurally for 51 of 64 prompts. There are
306 available atomic scores, 78 unavailable images and 72 scored images with
incomplete coverage, all retained in the evaluation.

| Measured process component | Seconds |
|---|---:|
| Shared two-holistic baseline | 222.875 |
| From-zero atomic increment: generation plus scoring | 1094.226 |
| Extra-holistic increment | 162.513 |

The increment ratio is 6.733 for this deployment, including its actual model
loading. Cached visual timing alone cannot establish an acquisition advantage
because loading and image-decoding boundaries differ. Historical original
failed-generation timing and atomic token records are incomplete; new complete
measurements do not reconstruct them.

A post-result diagnostic finds 100 under-scores and five over-scores among the
105 mean-reference errors. Requiring a gap greater than 0.25 from each of the
three raters in the same direction retains 53 events, including 51 under-scores.
The original 38-slot D/L/combined-atomic lists capture 5/0/1 of these events.
This reference sensitivity changes no selection and does not replace the
primary endpoints. Reference spread therefore does not explain all observed
under-scoring, but calibration transport, reference constructs and question
omissions remain causally unresolved. The negative development and full-cost
results support stopping expansion of this pipeline.

### 3.4 Human evidence

A single reviewer completed 64 prespecified stratified cases: 39 had clear
visible failures, and 25 reference scores were judged unreasonable. These
judgments provide examples of construct and reference ambiguity.

A separate authored panel uses 12 prompts, two seeds and two generators,
FLUX.2 and Ming, totaling 48 images. A bilingual fixed rubric receives 336
answers: 310 Yes, 21 No and five Uncertain. Among 331 certain judgments,
Qwen3.8 differs from the reviewer on five and Gemma4 on seven. The judges
disagree on six; three shared differences are human No with both judges Yes.
These are examples of shared omissions relative to the reviewer.

The prompt-paired Qwen-minus-Gemma difference is -0.48 percentage points
with interval [-2.68, 1.25]. Enumerating 32 hypothetical binary completions of
the uncertain answers preserves the difference because both judges predict
Yes on all five. These observations support a diagnostic role for the panel;
they do not establish a model ranking or validate the original image-score
acquisition task. Binary-token normalized probabilities are not calibrated
confidence in correctness.

## 4. Interpretation and limitations

The original pool supplies evidence that holistic–atomic discrepancy can
identify large reference-relative errors missed by disagreement. Strong
components explain the apparent combination value; a fixed external
development pool reverses the favorable ordering. Deployment costs further
restrict the circumstances in which acquisition might be worthwhile.

These findings concern fixed judges, references and observed distributions.
Original prospective near-prompt isolation is incomplete. The shared Qwen
holistic and atomic backend can produce dependent errors, and model training
exposure is unknown. Prompt-group uncertainty does not quantify variability
over arbitrary future generators. Post-reveal studies and reference
sensitivities remain exploratory. The external reserve is untested, and the
fresh panel is small, authored and single-reviewer. No causal explanation of
the external reversal has been isolated. The experiments do not measure a
time-series drift-monitoring system or real-world human labor savings.

## 5. Reproducibility and conclusion

Public manifests, frozen selection rules, model settings, costs and aggregate
results accompany the analysis code. Original row-level human labels, reviewer
identities, images and full logits have private or redistribution constraints.
The public verification command covers its named sampling and numerical claims;
full CPU replay requires the saved private inputs. The external analysis chain
reproduced five files byte-for-byte; the fresh human chain reproduced four.
GPU inference was not rerun during this editorial delivery.

The full technical manuscript, recorded variants, historical verification and
source links are retained in [the technical supplement](manuscript_v0.md).
The [evidence table](core_evidence_2026-10-05.md) associates each principal claim
with its source and limits. The [delivery guide](review_delivery_2026-10-05.md)
provides the current verification and replay commands.

The resulting research answer is conditional: atomic discrepancy has useful
error-discovery point estimates in the original setting, while combination
benefit, complete-cost superiority and external transfer remain unestablished.
Future audit designs should evaluate both primary endpoints against the
strongest component and account for full acquisition costs.

## References

1. Y. Hu et al. TIFA: Accurate and Interpretable Text-to-Image Faithfulness Evaluation with Question Answering. ICCV, 2023. arXiv:2303.11897.
2. J. Cho et al. Davidsonian Scene Graph: Improving Reliability in Fine-grained Evaluation for Text-to-Image Generation. ICLR, 2024. arXiv:2310.18235.
3. Z. Lin et al. Evaluating Text-to-Visual Generation with Image-to-Text Generation. ECCV, 2024. arXiv:2404.01291.
4. B. Li et al. GenAI-Bench: Evaluating and Improving Compositional Text-to-Visual Generation. arXiv:2406.13743, 2024.
5. A. Kamath et al. GenEval 2: Addressing Benchmark Drift in Text-to-Image Evaluation. arXiv:2512.16853, 2025.
6. J. Kossen et al. Active Testing: Sample-Efficient Model Evaluation. ICML, 2021.
7. E. Hossain et al. Agreement Overstates Evidence: Error Dependence in LLM Judge Consensus. arXiv:2609.22512, 2026.
8. S. Han et al. EvalMuse-40K: A Fine-Grained Benchmark with Comprehensive Human Annotations for Text-to-Image Generation Model Alignment Evaluation. AAAI, 2026. doi:10.1609/aaai.v40i6.42458.
