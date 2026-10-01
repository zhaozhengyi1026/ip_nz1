# When T2I Judges Agree and Are Wrong: Budgeted Human Auditing of Shared Evaluator Errors

Zhengyi Zhao

Draft v0 — 2026-09-30

> This draft is grounded in the frozen formal-test artifacts. The 64-case
> failure review is included only as a post-reveal exploratory analysis.
> Citations and venue formatting require a final pass.

## Abstract

Automatic vision-language judges make text-to-image evaluation scalable, but
human review remains necessary when evaluator errors affect benchmark
conclusions. Under a limited review budget, a common strategy is to inspect
examples on which judges disagree. That strategy cannot expose errors the
judges share. We test whether disagreement between two holistic judges misses
large human-relative errors and whether inconsistency between holistic and
atomic evaluation provides a better acquisition signal. Before revealing
formal-test labels, we freeze two holistic judges, a prompt-derived atomic
question-answering pipeline, development-only calibration, five deterministic
acquisition rules, three review budgets, and a generator holdout. On 2,600
EvalMuse image--prompt pairs, 78.3% of images and 79.2% of significant evaluator
errors fall in the holistic-agreement region; 65.1% of significant errors meet
a stricter same-direction common-error definition. At a 10% review budget,
disagreement-only selection recalls 11.0% of significant errors, while a
holistic--atomic discrepancy signal recalls 15.4%. A development-selected
combined rule recalls 13.2% and does not outperform discrepancy alone. The same
point-estimate ordering appears on a 600-image held-out generator, although the
paired-bootstrap intervals for the primary recall contrasts include zero.
Atomic scoring uses approximately twice as many visual calls as the
two-holistic baseline, and prompt-only atomic-question generation dominates
measured runtime. These results show that holistic agreement is not a low-risk
certificate in this setting, while also showing that a more elaborate combined
selector need not improve over a simpler discrepancy signal. We provide a
leakage-controlled audit pipeline, immutable selection receipts, and aggregate
reproducibility artifacts.

## 1. Introduction

Text-to-image (T2I) systems are commonly compared using automatic measures of
prompt--image alignment. Modern measures increasingly use vision-language
models (VLMs) as holistic judges or decompose a prompt into questions that can
be checked against an image [1–5]. Automatic evaluation reduces annotation
cost, but it creates a second reliability problem: an evaluator can assign an
incorrect score even when its output looks confident and agrees with another
evaluator.

Human auditing is one response, but realistic review budgets rarely cover an
entire benchmark. The operational problem is therefore not only whether an
automatic metric correlates with human scores in aggregate. It is which
individual samples should be sent to humans. Inter-judge disagreement is an
intuitive acquisition signal: when judges disagree, at least one may be wrong.
However, agreement does not imply correctness when judges share data,
architectural priors, evaluation templates, or task shortcuts. Recent work on
language-model judges demonstrates substantial correlated errors and shows that
consensus may contain much less independent evidence than its vote count
suggests [6,7].

This paper studies that issue in a fixed pool of T2I images. We compare two
cross-family holistic judges and an atomic question-answering score. The atomic
pipeline is not treated as ground truth. Instead, inconsistency between the
calibrated holistic mean and the calibrated atomic score is used as a
label-free risk signal. We ask:

1. How often do two holistic judges agree while sharing large errors relative
   to independent human scores?
2. Under the same human review budget, which label-free signal finds the most
   significant errors and captures the most total error mass?
3. Does the ordering transfer to a generator excluded from development?
4. Is any apparent gain commensurate with the extra inference cost?

We answer these questions with a development/test separation and a one-way
label reveal. All calibration, thresholds, selection rules, budgets, random
seeds, missingness handling, and primary comparisons were committed before the
2,600 formal-test labels were exported. The formal result supports the problem
diagnosis more strongly than the proposed combined selector. Most significant
errors occur where the holistic judges agree. Holistic--atomic discrepancy has
the strongest point estimate at the primary large-error threshold, but the
development-selected combination of discrepancy and disagreement is worse than
discrepancy alone. This negative result is central rather than incidental.

Our contributions are:

- a preregistered fixed-budget audit of two cross-family holistic T2I judges
  against independent human scores, with test selections frozen before label
  reveal;
- a measurement of the agreement-region blind spot across 20 observed
  generator slices;
- a matched-human-budget comparison of random, disagreement, prompt
  complexity, atomic-only, holistic--atomic discrepancy, and a
  development-selected combined rule, with prompt-cluster bootstrap intervals
  and a generator holdout; and
- a cost and failure-coverage account showing both the promise and expense of
  atomic decomposition, together with a documented negative result for the
  combined rule.

We do not claim to be the first to identify correlated judge errors, misleading
consensus, evaluator drift, or T2I metric failures. The contribution is the
specific budgeted T2I audit and its evidence boundary.

## 2. Related work

### 2.1 T2I alignment evaluation

CLIPScore established a reference-free image--text similarity measure [1]. TIFA
decomposes prompts into questions and uses visual question answering for
interpretable faithfulness evaluation [2], while DSG structures prompt content
as a scene graph [3]. VQAScore and GenAI-Bench use image-to-text generation for
alignment evaluation [4]. EvalMuse provides overall and fine-grained human
annotations over a diverse T2I image pool [5], which makes evaluator-error
analysis possible without treating an automatic atomic label as truth.

GenEval 2 directly studies benchmark drift and compares holistic VQAScore with
atomic TIFA-style evaluation across newer generators [8]. It therefore blocks
claims that holistic--atomic comparison or cross-generator metric drift is new.
Our objective differs: we freeze a pool and rank individual images for limited
human audit, rather than construct a successor benchmark or propose a new
alignment metric.

### 2.2 Judge reliability and dependent errors

Agreement is informative only to the extent that judge errors supply
independent evidence. Goel et al. study correlated errors in language models
[9]. Hossain et al. measure error-dependence in banks of LLM judges, estimate
effective ensemble size, and use a small trusted set to choose among
dependence-aware preference filters [6]. This is the closest conceptual
neighbor: it already establishes that consensus can overstate evidence.
However, its main task is pairwise text-response preference evaluation, and its
action is to retain reliable automatic decisions. Our task uses continuous
single-image T2I alignment scores and sends risky items to humans under a fixed
review budget.

Yang et al. frame judge replacement as a measurement-validity problem and
recommend dataset slices, error-dependence estimates, and protocol audit trails
[7]. Kumar et al. show that multimodal judges can preserve ranking ability while
providing uninformative absolute-score intervals [10]. Together these results
motivate separating useful acquisition ranking from claims that automatic
scores are intrinsically reliable.

### 2.3 Limited-label evaluation

Query by Committee introduced disagreement-based label acquisition [11]. Active
Testing and Active Surrogate Estimators target label-efficient model evaluation
[12,13], while constrained active sampling, Metric Match, and
prediction-powered evaluation address reliable human or judge evaluation with
limited labels [14–17]. Many of these methods estimate population statistics or
rank systems. We instead measure deliberate discovery of high-error individual
items. This distinction does not imply priority; it defines the acquisition
objective and appropriate metrics.

### 2.4 T2I audit landscape

FailureAtlas actively searches a prompt space for systematic generator failure
slices [18]. DefaultShift audits changes in unspecified semantic attributes
when accelerated generators replace reference models [19]. Bias at the End of
the Score audits demographic behavior of reward models used in T2I systems
[20]. These works make any broad “first T2I audit” claim untenable. Our audited
object is narrower: errors made by automatic alignment evaluators on an already
generated image pool.

## 3. Problem formulation

Each item \(i\) contains a prompt and one generated image. Let \(y_i\in[0,1]\)
be its normalized human overall-alignment score. Two development-calibrated
holistic judges produce \(s_{1i}\) and \(s_{2i}\). The fixed automatic score
being audited is

\[
q_i = (s_{1i}+s_{2i})/2.
\]

The continuous audit error is \(e_i=|q_i-y_i|\). A significant error is
\(E_i=1[e_i>\delta]\), with preregistered primary threshold \(\delta=0.25\)
and sensitivity thresholds 0.125 and 0.20. Holistic disagreement is
\(d_i=|s_{1i}-s_{2i}|\). The primary agreement region is \(d_i\le 0.10\), with
sensitivity values 0.05 and 0.20.

A common error is an item in the agreement region for which both holistic
judges individually differ from \(y_i\) by more than \(\delta\) and their
errors have the same sign. This definition is intentionally stricter than an
error in the averaged score.

Atomic questions are generated from the prompt without inspecting the image or
human label. Image-level answers yield an atomic score \(a_i\), which is mapped
to the human-score scale using a low-capacity development-fitted calibration
\(g\). The discrepancy signal is

\[
c_i = |q_i-g(a_i)|.
\]

Given review budget \(B\), an acquisition method selects exactly \(B\) items.
Primary outcomes are Error Recall@B and Captured Error Mass@B:

\[
\text{Recall@B}=\frac{\sum_{i\in S_B}E_i}{\sum_i E_i},\qquad
\text{Mass@B}=\frac{\sum_{i\in S_B}e_i}{\sum_i e_i}.
\]

Precision@B and mean residual error among unselected rows are secondary.

## 4. Experimental design

### 4.1 Data and split

We use EvalMuse overall human alignment scores. The source audit contains
32,717 usable image--prompt rows, 2,991 prompt groups, and 20 generators. Each
overall score has three or six underlying ratings. We use 400 prompt-disjoint
replacement-development rows for calibration and rule selection. The formal
test contains 2,600 images: 2,000 from generators represented in development
and 600 Dreamina v2.0 Pro images from a generator completely excluded from
development. Development and formal test have no prompt overlap. Each held-out
prompt has a matched seen-generator prompt group, so prompt group rather than
image is the uncertainty-resampling unit.

The public repository and dataset card provide open licenses for code and
dataset metadata, but they do not establish redistribution rights for every
upstream generated image. We therefore release manifests, hashes, scripts, and
aggregate results, not raw images.

### 4.2 Judges and atomic scoring

Holistic judge A is Qwen3-VL-8B-Instruct and judge B is Gemma-3-12B-IT. Both
receive the same single-image binary alignment question, and their normalized
Yes probabilities are independently calibrated on development labels. The
audited score is fixed as their mean.

Qwen3-VL also serves as the atomic backend. Prompt-only generation constructs
pixel-verifiable claims and Yes/No questions under a frozen schema. The same
question set is reused for every image sharing a prompt. This reuse prevents
image-conditioned question selection, but the shared Qwen backend means atomic
and holistic-A errors are not independent.

Question generation yields valid frozen sets for 1,851 of 2,000 formal prompt
groups and explicit failures for 149. At image level, 209 of 2,600 rows have no
usable atomic information. Missing atomic rows are never imputed. Every
selection method receives the same proportional atomic-failure stratum under
the frozen policy.

### 4.3 Calibration and acquisition methods

Development-only five-fold cross-validation chooses isotonic calibration for
both holistic channels and logistic calibration for the atomic channel. The
formal test applies these mappings without refitting.

We compare:

- **Random:** uniform selection over 100 frozen seeds (6910–7009).
- **Disagreement:** descending \(d_i\).
- **Complexity:** a frozen prompt/atomic-complexity rank.
- **Atomic only:** descending atomic risk.
- **Discrepancy:** descending \(c_i\).
- **Combined:** a fixed weighted average of percentile-ranked disagreement and
  discrepancy. Development selects weight 0.25 on disagreement and 0.75 on
  discrepancy.

Budgets are 5%, 10%, and 20%, with 10% primary. Selections are frozen
separately for all, seen-generator, and held-out pools. An uncertainty method
is omitted because no available label-free confidence signal passed a
development validation gate; low alignment score is not renamed uncertainty.

### 4.4 Label isolation and statistics

The code commit containing the complete selection freeze precedes formal label
export. The one-way reveal gate recomputes the freeze against the current
manifest, calibrated features, protocol constants, and implementation hashes
before exporting exactly the 2,600 test labels. No threshold, alpha,
missingness rule, method, budget, seed, or primary outcome changes after reveal.

We use 2,000 paired percentile-bootstrap replicates with seed 6910 and resample
prompt groups. The preregistered primary inferential comparison is combined
minus discrepancy for overall Recall@10% and Mass@10%. Combined minus
disagreement is the conceptual comparison. Random-seed variability is reported
separately from sampling uncertainty.

## 5. Results

### 5.1 Agreement does not certify low risk

The formal pool contains 803 significant errors at \(\delta=0.25\) and total
absolute error mass 502.307. Holistic disagreement has little association with
absolute error (Pearson 0.032; Spearman 0.038). At the primary agreement
threshold, 78.3% of all images lie in the agreement region, as do 79.2% of all
significant errors. A stricter 523 errors, or 65.1% of all significant errors,
are same-direction common errors. Disagreement@10% captures only 0.96% of them.

The mechanism is not confined to one generator. Across the 20 observed
generator slices, 63.3% to 87.5% of significant errors lie in the agreement
region. The held-out Dreamina slice is 83.1%. The seen-generator slices contain
only 104–106 images each, so these are descriptive slices rather than
separately powered tests.

![Fraction of significant errors in the holistic-agreement region by generator.](figures/agreement_errors_by_generator.png)

Agreement-threshold sensitivity preserves the qualitative finding. At
thresholds 0.05, 0.10, and 0.20, respectively, 50.4%, 79.2%, and 96.9% of
primary significant errors are inside the agreement region, while
disagreement@10% recalls 0.56%, 0.96%, and 4.02% of corresponding common
errors. The increasing region size is mechanical and should not be interpreted
as independent replication.

### 5.2 Fixed-budget error discovery

At the overall 10% budget, discrepancy has the strongest point estimates:

| Method | Error Recall | Precision | Captured error mass |
|---|---:|---:|---:|
| Random, 100-seed mean | 0.1008 | 0.3114 | 0.1008 |
| Disagreement | 0.1096 | 0.3385 | 0.1068 |
| Complexity | 0.0897 | 0.2769 | 0.0930 |
| Atomic only | 0.0859 | 0.2654 | 0.0945 |
| Discrepancy | **0.1544** | **0.4769** | **0.1259** |
| Combined | 0.1320 | 0.4077 | 0.1176 |

![Frozen acquisition results across review budgets.](figures/formal_budget_curves.png)

Combined minus discrepancy Recall is -0.0224 with 95% CI [-0.0454, 0.0013],
and its mass difference is -0.0082 [-0.0240, 0.0084]. These intervals cross
zero and are inconclusive rather than evidence of equivalence. The precision
difference is -0.0692 [-0.1241, -0.0137], unfavorable to combined. Relative to
disagreement, combined improves Recall by 0.0224 [-0.0060, 0.0507] and mass by
0.0108 [-0.0092, 0.0295]; neither interval excludes zero.

The ranking is threshold-dependent. At error threshold 0.20, discrepancy Recall
is 0.1320 versus 0.1103 for disagreement. At 0.125, discrepancy Recall falls to
0.1106, slightly below disagreement and combined at 0.1136. The evidence
therefore supports discrepancy primarily as a large-error acquisition signal,
not a universally dominant ranking.

### 5.3 Held-out generator

The held-out pool contains 237 significant errors among 600 images. At a 10%
budget, discrepancy achieves Recall/Precision/Mass of 0.1603/0.6333/0.1415;
combined achieves 0.1350/0.5333/0.1247; disagreement achieves
0.0886/0.3500/0.1016; and random means are 0.0946/0.3737/0.0975.

Combined minus discrepancy Recall is -0.0253 [-0.0672, 0.0139], and the mass
difference is -0.0168 [-0.0506, 0.0132]. Combined minus disagreement improves
Recall by 0.0464 [-0.0042, 0.0939] and precision by 0.1833 [0.0298, 0.3222].
The same point-estimate ordering as the overall pool is encouraging, but one
fixed holdout does not support generalization to arbitrary generators.

### 5.4 Cost and failure coverage

The two holistic passes require 5,200 visual calls and 921.11 measured inference
seconds. Atomic image scoring adds 10,462 visual calls and 877.85 measured
seconds, 2.012 times as many visual calls as the holistic layer. Prompt-only
claim/question generation records 7,404 successful calls and at least 26,485.41
inference seconds. The latter is a lower bound because failed prompt groups do
not retain complete per-call timing.

No independently frozen, cost-matched third holistic judge was run before label
reveal. We therefore do not claim that discrepancy is superior to every use of
the same compute. Atomic information is materially more expensive in calls and
pipeline complexity, even when batched image scoring is fast on an H800.

### 5.5 Exploratory oracle ceiling

This analysis was not part of the prereveal formal protocol. A non-deployable
oracle that ranks by true absolute error reaches overall Recall 0.3238 and mass
0.2329 at the 10% budget. Discrepancy reaches about 47.7% and 54.0% of those
ceilings. This gap indicates room for better label-free acquisition but does not
specify a way to achieve it.

### 5.6 Exploratory failure-case review

One reviewer completed all 64 frozen cases, with exact coverage and taxonomy
validation. The sample was deliberately stratified and is not a prevalence
sample. Overall, 39/64 cases (60.9%) had a clear visible prompt--image failure,
while 25/64 (39.1%) were marked `no_clear_failure`. Among the 39 visible
failures, 22 were catastrophic, 13 material, and 4 minor; 37/39 were judged
directly pixel-verifiable. The largest primary categories were global-scene
failure (14), fine-grained entity failure (6), text or symbol failure (5), and
action or interaction failure (4).

Visible failures occurred in 12/20 common errors missed by disagreement, 11/20
disagreement true positives, 3/4 discrepancy-unique true positives, and 13/20
nominal discrepancy false positives. After score reveal, the reviewer judged
25/64 benchmark reference scores unreasonable and 5/64 uncertain. In the
nominal discrepancy-false-positive stratum, 7/20 reference scores were judged
unreasonable and 4/20 uncertain. These observations do not replace the frozen
human labels or change formal precision. They suggest that some apparent false
positives can arise from construct mismatch or reference-score noise, which is
precisely why high-risk items still require human inspection. With one reviewer
and no adjudication, the taxonomy and reference-score judgments remain
exploratory.

## 6. Discussion

The strongest result is diagnostic. Two cross-family holistic judges agree on
most images, yet their agreement region contains roughly four fifths of large
errors. Disagreement is therefore a poor certificate for deciding which items
can safely remain automatic. This finding is consistent with general work on
dependent judge errors [6,9], but supplies a concrete T2I fixed-budget case.

Holistic--atomic discrepancy is more useful than disagreement for finding the
largest errors in point estimates. The benefit is not equivalent to declaring
the atomic evaluator correct. A discrepancy can arise because the holistic
score is wrong, the atomic score is wrong, calibration differs, or the two
represent different constructs. Its usefulness is empirical and threshold
specific.

The combined selector's failure is informative. Development assigned positive
weight to disagreement, but disagreement is nearly uncorrelated with formal
absolute error. Adding it dilutes the stronger discrepancy ranking. Other
possible explanations include calibration plateaus, missing atomic values, and
shared Qwen errors between holistic judge A and the atomic backend. The current
experiment does not causally isolate these explanations, so they remain
hypotheses for future work.

For deployment, the results suggest three practices. First, validate an
acquisition signal against the actual audit objective rather than assuming
judge disagreement is uncertainty. Second, compare a proposed combination
against every strong component, not only random or disagreement. Third, report
inference and prompt-construction cost alongside human-label efficiency.

## 7. Limitations

The study uses one dataset, one human-score construct, two holistic models, and
one atomic backend. Qwen3-VL and Gemma 3 were released after EvalMuse became
public; their disclosed training corpora are not sufficiently granular to rule
out exposure. The experiment therefore cannot be described as a clean
zero-shot audit.

The held-out analysis contains one generator. Prompt-cluster intervals quantify
sampling uncertainty in the observed pool, not variability over a population of
future generators. The atomic backend overlaps with holistic judge A, and 149
prompt groups fail strict question generation. The prompt-generation runtime is
a lower bound. No prereveal cost-matched extra-judge baseline or alternate
atomic backend exists, limiting compute-fair and implementation-robustness
claims.

The human scores are existing multi-rater dataset labels, so “10% budget” means
offline access to 10% of image-level aggregate labels, not one new annotation
operation per image. The 64-case failure review is exploratory and was performed
by one reviewer; it cannot establish a new multi-rater taxonomy or replacement
gold standard.

Finally, the public code and metadata licenses do not necessarily grant
redistribution rights for every generated image. Reproduction therefore
requires obtaining EvalMuse from its source and validating file hashes rather
than downloading images from this repository.

## 8. Conclusion

In this frozen T2I audit, holistic judge agreement hides rather than resolves
many large evaluator errors. Holistic--atomic discrepancy is a useful but
costly ranking signal for large errors, while the preregistered combined rule
does not improve on discrepancy alone. Limited human review should therefore be
allocated using acquisition signals validated for error discovery, not by
treating consensus as evidence of safety. Equally, proposed audit methods
should be judged against their strongest component and their full inference
cost. The resulting contribution is a bounded empirical diagnosis and a
reproducible negative result, not a universal solution to evaluator drift.

## References (working list)

1. Hessel et al. CLIPScore: A Reference-free Evaluation Metric for Image Captioning. EMNLP 2021.
2. Hu et al. TIFA: Accurate and Interpretable Text-to-Image Faithfulness Evaluation with Question Answering. ICCV 2023.
3. Cho et al. Davidsonian Scene Graph: Improving Reliability in Fine-grained Evaluation for Text-to-Image Generation. 2023.
4. Lin et al. Evaluating Text-to-Visual Generation with Image-to-Text Generation. ECCV 2024.
5. Han et al. EvalMuse-40K: A Reliable and Fine-Grained Benchmark with Comprehensive Human Annotations for Text-to-Image Generation Model Evaluation. AAAI 2026.
6. Hossain, Yousefi, and Lim. Agreement Overstates Evidence: Error Dependence in LLM Judge Consensus. arXiv:2609.22512, 2026.
7. Yang, Hou, and Yang. When the Judge Changes, So Does the Measurement: Auditing LLM-as-Judge Reliability. arXiv:2607.08535, 2026.
8. Kamath et al. GenEval 2: Addressing Benchmark Drift in Text-to-Image Evaluation. arXiv:2512.16853.
9. Goel et al. Correlated Errors in Large Language Models. 2025.
10. Kumar et al. VLM Judges Can Rank but Cannot Score: Task-Dependent Uncertainty in Multimodal Evaluation. arXiv:2604.25235, 2026.
11. Seung, Opper, and Sompolinsky. Query by Committee. COLT 1992.
12. Kossen et al. Active Testing: Sample-Efficient Model Evaluation. ICML 2021.
13. Kossen et al. Active Surrogate Estimators. 2022.
14. Ruan et al. Better than Random: Reliable NLG Human Evaluation with Constrained Active Sampling. AAAI 2024.
15. Unell et al. Metric Match: A Subset Selection Approach to Evaluating LLM Judge Reliability. 2026.
16. Prediction-Powered Ranking of Large Language Models. 2024.
17. Gao et al. Which Metrics Save the Most Human Annotation? Prediction-Powered Evaluation and Meta-Evaluation. 2026.
18. Chen et al. FailureAtlas: Actively Discovering T2I Failure Slices. 2025.
19. Yin et al. DefaultShift: Auditing Semantic Default Shift in Accelerated Text-to-Image Models. arXiv:2608.21784, 2026.
20. Abdel Magid et al. Bias at the End of the Score. CVPR 2026.
