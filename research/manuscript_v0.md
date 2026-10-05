# When T2I Judges Agree and Are Wrong: Budgeted Human Auditing of Shared Evaluator Errors

Zhengyi Zhao

Draft v12 — 2026-10-05

> This draft is grounded in the frozen formal-test artifacts. The 64-case
> failure review is included only as a post-reveal exploratory analysis.
> Additional compute/backend studies are also explicitly post-reveal exploratory.
> The bibliography and numeric citation coverage were audited on 2026-10-01.

## Abstract

Automatic vision-language judges make text-to-image evaluation scalable, but
human review remains necessary when evaluator errors affect benchmark
conclusions. Under a limited review budget, a common strategy is to inspect
examples on which judges disagree. That strategy can miss errors the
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
combined rule recalls 13.2%, without establishing an improvement over discrepancy alone. The same
point-estimate ordering appears on a 600-image held-out generator, although the
paired-bootstrap intervals for the primary recall contrasts include zero.
Atomic scoring uses approximately twice as many visual calls as the
two-holistic baseline, and prompt-only atomic-question generation dominates
measured runtime. These results show that holistic agreement is not a low-risk
certificate in this setting, while also showing that a more elaborate combined
selector need not improve over a simpler discrepancy signal. We provide a
label-isolated audit pipeline, immutable selection receipts, and aggregate
reproducibility artifacts. A later text audit identifies a cross-split
near-duplicate prompt gap; retrospective exclusions preserve the observed
method ordering but do not repair prospective prompt isolation.
An additional metadata-unused fixed-pipeline follow-up likewise does not
establish combined superiority; it remains post-original-reveal evidence.
A 384-image external development pilot reverses the discrepancy-versus-disagreement
point ordering and shows unfavorable from-zero atomic acquisition costs. It is
development evidence, not independent reserve confirmation.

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
independent evidence. Kim et al. study correlated errors in language models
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

Budgeted inspection of correlated LLM-agent outputs also precedes this work:
Zavattari et al. study confidence-based audits and sequential transfer across
persistent agents [21]. Liu et al. audit text-to-SQL judges using human reference
sets, disagreement adjudication and unanimity-based human routing [22]. We do
not claim novelty for budgeted oversight or disagreement-guided review. Our
specific evaluation concerns one-shot discovery of continuous T2I alignment-score
errors, not sequential fleet inspection or retained-set judge agreement.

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

Here, "significant error" denotes exceeding a prespecified error-magnitude
threshold, not statistical significance or rejection of a hypothesis test.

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

For a pool of \(N\) images and \(|S_B|=B\), these are

\[
\text{Precision@B}=\frac{\sum_{i\in S_B}E_i}{B},\qquad
\text{Residual@B}=\frac{\sum_{i\notin S_B}e_i}{N-B}.
\]

Recall counts threshold-exceeding error events, whereas mass includes all
absolute score differences, including those below the error threshold. These
are acquisition endpoints: selecting an image does not change its original
automatic score or establish successful human correction. Residual error
describes only unselected images, not an unbiased estimate of whole-pool
quality or recovery of a generator ranking. Empty denominators yield undefined
metrics in the implementation rather than zero performance.

## 4. Experimental design

### 4.1 Data and split

We use EvalMuse overall human alignment scores. The source audit contains
32,717 usable image--prompt rows, 2,991 prompt groups, and 20 generators. Each
overall score has three or six underlying ratings. We use 400 prompt-group-ID-disjoint
replacement-development rows for calibration and rule selection. The formal
test contains 2,600 images: 2,000 from generators represented in development
and 600 Dreamina v2.0 Pro images from a generator completely excluded from
development. Development and formal test have no prompt-group-ID overlap. A final
label-free text audit found10 highly similar cross-split pairs affecting9 test
groups, including one differing only in whitespace/case. Thus group-ID separation
does not establish near-duplicate prompt isolation; the frozen split was not
changed after reveal. Each held-out
prompt has a matched seen-generator prompt group, so prompt group rather than
image is the uncertainty-resampling unit.

The public repository and dataset card provide open licenses for code and
dataset metadata, but they do not establish redistribution rights for every
upstream generated image. We therefore release manifests, hashes, scripts, and
aggregate results, not raw images.

An additional post-reveal label-free image screen decoded all3000 original
development/test images and compared1,040,000 cross-split pairs using a fixed
64-bit horizontal dHash distance≤4. Two candidate pairs show related Kolors
blackboard/landscape compositions with visibly different text and geometry.
Agent-only inspection does not establish same-source duplicates; this screen
also cannot exclude crop/rotation or semantic similarities. Neither these
candidates nor the earlier zero exact-byte/RGB duplicates certify visual
independence. The frozen split was not changed.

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

The frozen calibration receipt records400 observations for each holistic
channel and363 for the atomic channel after37 missing atomic rows are excluded
from calibration fitting. Five folds are assigned deterministically by sample
ID with seed6910; the replacement-development manifest contains400 distinct
prompt-group IDs, one per image. The calibration candidate is chosen by
out-of-fold RMSE, with MAE and method name as tie breakers. This procedural
group-ID separation does not resolve the near-text isolation limitation.

We compare:

- **Random:** uniform sampling within the atomic-available stratum over
  100 frozen seeds (6910–7009), with the same fixed proportional failure-stratum
  allocation and selected failure rows as every other method; not unrestricted
  uniform sampling from the entire pool.
- **Disagreement:** descending \(d_i\).
- **Complexity:** descending number of frozen atomic questions among
  atomic-available rows, with sample-ID tie breaking. This is a question-count
  proxy, not linguistic complexity or independently validated task difficulty.
- **Atomic only:** descending atomic risk \(1-g(a_i)\); low calibrated
  alignment is a risk proxy, not a model-confidence estimate.
- **Discrepancy:** descending \(c_i\).
- **Combined:** a fixed weighted average of percentile-ranked disagreement and
  discrepancy. Development selects weight 0.25 on disagreement and 0.75 on
  discrepancy.

Within each pool's atomic-available stratum, percentile ranks use average ranks
for equal values, scaled by \(n-1\) to \([0,1]\) (zero for a singleton).
The combined score is \(0.25R(d_i)+0.75R(c_i)\), sorted descending; all
deterministic score ties are broken by ascending sample ID. If \(F\) of
\(N\) pool rows lack atomic scores, their review allocation is
\(\lfloor BF/N+0.5\rfloor\), capped by stratum size, with any capacity
overflow handled by the other stratum. Failure IDs use the same fixed
seed6910 shuffle for every method; the remaining budget uses available-row
rankings. These details are frozen implementation rules, not adjustments made
in response to test labels.

Budgets are 5%, 10%, and 20%, with 10% primary. Selections are frozen
separately for all, seen-generator, and held-out pools. An uncertainty method
is omitted from the formal experiment because no validated confidence signal
was frozen before reveal; low alignment score is not renamed uncertainty.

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
separately from sampling uncertainty. The100-seed variation is conditional on
the shared fixed failure-stratum allocation and IDs; it does not vary that
layer or represent unrestricted whole-pool uniform sampling uncertainty.

### 4.5 Separate fixed-pipeline metadata-unused follow-up

To examine a pool separated from previously used prompts under an explicit
lexical rule, we froze a separate follow-up protocol before new follow-up model
outputs. This study is post-original-reveal, not a replacement formal test or
a repair of its isolation gap. The full raw-label source had already been
audited; metadata non-use must not be described as never-seen reference labels.

On all 2,991 unique source prompt texts, we fit character-within-word TF-IDF
3--5-grams. Undirected edges join cosine similarity at least 0.8 or
symbol-preserving whitespace/case equivalence. Connected components intersecting
the known-used union of original, replacement-development, pilot, and smoke
manifests are excluded. This leaves 4,643 eligible images in 363 prompt groups
and 362 lexical components. The rule is conservative lexical grouping, not
semantic-isolation certification or an effect-selected threshold.

The frozen sample contains 2,500 seen-generator and all 100 eligible Dreamina
images. One seen image is reserved for each held-out prompt; remaining seen
images are filled by deterministic component round-robin with SHA-256 ordering.
No new development pool or calibration fit is introduced. Original model
revisions, holistic and schema-v9 question templates, calibration mappings,
audited target, combined weight 0.25, and atomic-failure handling are retained.
All three pools, three budgets, five deterministic methods, and 100 random
seeds were frozen before follow-up label export. Paired intervals use
2,000 lexical-component bootstrap replicates, not independent images or raw
prompt IDs. The primary overall 10% contrasts are combined minus discrepancy
for recall and mass; discrepancy minus disagreement is a fixed secondary
contrast. Original threshold sensitivity remains unchanged.

Prompt-only generation has completed: 331 groups have successful schema records and
32 fail strict claim repair. The single original-policy retry recovers none.
There are 1,468 claims, 1,436 valid claims, and 1,436 questions; failed groups
affect 230 sampled images (218 seen and 12 held-out), which remain in the pool.
Four of the successful records contain no valid questions, affecting another
28 images; total atomic unavailability is258 images, not only the230 images
from generation failures. All follow the frozen missingness policy.
Structural compliance is not semantic completeness: an agent-only diagnostic
inspection of the three lowest-source-coverage successes finds possible text
omission, unsupported person presence, subjective beauty, and omitted spatial
requirements. These are adverse diagnostic cases, not a representative human
review or an estimated population failure rate. Frozen questions are not edited
in response.

All images subsequently passed full local and remote validation and pixel
decoding. Original model scoring completed, and945 selection groups were frozen
and independently reconstructed before follow-up label export (commit e1cdf40).
Results are reported separately in§5.13. The small
held-out pool is descriptive, and the follow-up cannot establish exact
matched-compute superiority, arbitrary-generator generalization, or equivalence
from intervals crossing zero. Protocol, membership, and question-generation
evidence are recorded in `fixed_pipeline_followup_protocol_v1.md`,
`fixed_pipeline_followup_sample_freeze.json`, and
`followup_question_generation_results_2026-10-02.md`.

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

At this same10% budget, mean absolute error among unselected images is
0.1930 for random (100-seed mean),0.1917 for disagreement,0.1947 for complexity,
0.1944 for atomic only,0.1876 for discrepancy and0.1894 for combined.
These descriptive residuals concern only the unreviewed rows; they are not
the whole-pool error after replacing reviewed scores, an unbiased population
estimate or a generator-ranking guarantee.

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

![Exploratory single-reviewer judgments within the four frozen review strata.](figures/failure_review_by_stratum.png)

The strata have unequal sizes (20/20/4/20); bars describe within-stratum
judgments, not population prevalence. Visible-failure and unreasonable-reference
judgments may overlap and must not be added as disjoint categories.

### 5.7 Post-reveal compute and backend supplements


After the formal label reveal, we ran two additional holistic passes with a
fixed alternative full-description template, and Gemma atomic scoring on the
unchanged claim-question set. These analyses do not constitute new blinded
confirmation. Channel calibrations use development labels only; supplementary
selected IDs were persisted before the supplemental evaluation script read
test labels. The audited target remains the original calibrated holistic mean.

For the extra-call control, four-score range is compared with original
Qwen atomic discrepancy. Both routes fall back to original disagreement when
fewer than two valid questions exist or Qwen atomic is unavailable. At overall
5/10/20% review budgets, atomic recall is 8.59/15.57/27.15%, versus
6.10/11.21/21.67% for extra holistic scoring. Paired prompt-cluster difference
intervals are [0.00,5.07], [1.04,7.93], and [1.23,9.95] percentage points,
respectively (2000 replicates, seed 6910, exploratory unadjusted intervals).
Seen-generator intervals all cross zero; this is not uniform subgroup evidence.
On precisely the same 2344 eligible images, extra holistic scoring takes
456.97 measured inference seconds, versus 874.11 for Qwen atomic scoring.
Thus this control is not GPU-time matched and does not establish compute-fair
superiority. Full-pool acquisition cost remains payable before human selection.

Backend comparisons apply the same full-question-set availability rule:
any nonbinary first word or Yes/No mass below 0.5 makes that image's atomic
aggregate unavailable. Both backends share disagreement fallback on the union
of 378 unavailable images. At the full-pool 10% budget, separately isotonic-
calibrated Gemma-minus-Qwen recall is −2.49 percentage points, CI
[−4.62,−0.38]. Without calibration it is +0.12, CI [−2.34,2.67]. On the
2222 common-available images, calibrated difference is −1.58, CI
[−3.75,0.57]. These results show sensitivity to calibration and missingness,
not an intrinsic ordering of backend visual ability. Common-subset budgets
and error denominators differ from full-pool ones. On that exact common set,
Qwen/Gemma atomic inference takes 799.99/1524.45 seconds for 9466 calls each.

Supplemental sources, calibrations, derived features and frozen selections
were independently verified. Three mass thresholds, two calibration rules,
two eligibility scopes, three pools and three budgets yield 108 paired
sensitivity comparisons. Complete aggregates, intervals and limitations are
recorded in `research/exploratory_compute_robustness_results_v1.md`.
Subsequent closer-resource holistic controls and cost–effect curves are
reported in Section5.8; claim-to-question wording sensitivity is reported in
Section5.11. These post-reveal supplements do not establish exact matched-compute
superiority or robustness of the complete claim-extraction pipeline.

### 5.8 Closer-resource and answering-wrapper sensitivity

A further post-reveal supplement adds two verification-worded holistic
channels and a verification-worded Qwen atomic answering wrapper, preserving
the original questions and audited two-score mean. Three development-only
isotonic maps were independently rebuilt; all 7800 mapped test rows and 90
fixed selection groups were verified before evaluating the new selections.

Against the four-extra-holistic-call control, original atomic recall is
8.09/14.07/25.53% versus 5.85/12.08/22.17% at 5/10/20% human budgets. The
paired differences are +2.24/+1.99/+3.36 percentage points, with unadjusted
95% prompt-cluster intervals [-0.25,4.68]/[-1.15,5.08]/[-0.65,7.32]. Thus
superiority remains unestablished under this closer-resource comparison.
Both routes fall back to original disagreement when original atomic is
unavailable or has fewer than four questions (1806 images are eligible).
Full-pool incremental visual inference costs are 980.44 s for the four
holistic calls and 877.85 s for original atomic, a ratio of 1.117. This is
not exact matched compute; costs exclude shared original holistic scoring,
loading and question generation, and are charged upfront for the pool.

![Post-reveal incremental visual cost and error recall under resource controls.](figures/exploratory_resource_cost_effect.png)

The cost axis excludes shared holistic scoring, loading and question generation;
it is not full-pipeline cost, billing or an exact matched-compute comparison.
The fifteen displayed points are recall point estimates without plotted
confidence intervals; paired intervals are reported in the text and artifacts.

Answering-wrapper sensitivity covers identity/development isotonic maps,
shared-unavailable fallback/common-available subsets, three mass thresholds,
three generator pools and three budgets (108 pairs, 2000 bootstrap replicates
each). At 10% budget on the full pool, verification-minus-original recall
differences are +0.12pp for identity and +0.25pp for isotonic, with intervals
[-1.38,1.75]/[-1.64,2.13]. On the 2391 common-available images they are
+0.41pp for both maps, with intervals [-1.42,2.15]/[-1.45,2.36]. Neither
improvement nor equivalence is established. Both wrappers leave the same
209 question-generation failures unavailable. This changes answer wording
only and does not establish question-generation-template robustness.

### 5.9 Descriptive complexity and human-score-spread slices

Post-reveal fixed-bin descriptive slices use the original automatic features
and individual EvalMuse human scores. All 2600 image-path/prompt/reference joins
and 93 aggregate slices were independently reconstructed. Original atomic-count
bins 0/1--3/4--6/7+ contain 209/585/1645/161 images, with large-error rates
30.14/37.09/29.60/22.36%. Zero questions represent generation unavailability,
not easy prompts; these associations do not establish a complexity effect.

For normalized individual-score population standard deviation bins
0/(0,0.125]/(0.125,0.25]/>0.25, counts are 557/1204/610/229 and large-error
rates 34.47/31.89/31.48/15.28%. Thus large evaluator/reference discrepancies
also occur when the human raters agree exactly (192 of 557 images in that bin).
Human dispersion does not identify which score is correct; reference averaging,
generator mix and bounded-score effects can influence these descriptions.
Rater count is reported separately, not treated as disagreement. These are
exploratory associations without a causal or per-slice superiority claim.

### 5.10 Development-only response-entropy candidate

A post-reveal development-only check evaluates the fixed mean normalized
binary entropy of the two original raw Yes/No probabilities. This is answer-
distribution entropy, not calibrated evaluator-error confidence. The fixed
primary10% budget captures14 of104 development large errors (13.46% recall).
Relative to uniform-random expected recall10%, the2000 prompt-cluster bootstrap
95% interval is[-2.60,10.41] percentage points. The prespecified exploratory
gate (positive lower endpoint) fails; no new validated test baseline is claimed.
The descriptive20% result does not replace the primary gate. This is neither
a retrospective prereveal validation nor evidence that all uncertainty methods
are ineffective. No test labels are used in this check.

### 5.11 Claim-to-question wording sensitivity

A further post-reveal exploratory supplement regenerated questions from the same
frozen claims, preserving source spans, claim IDs, expected answers and order.
The original visual answering wrapper, model revision and holistic target were
held fixed. Separate fixed isotonic maps were fitted on development data only.
This changes question wording, not claim extraction or semantic decomposition.

Of1851 originally available test prompt groups,1850 passed generation and one
failed strict validation;149 inherited failures remained unavailable. Of8129
successful questions,4662 (57.35%) exactly matched their original wording.
The2600-image scoring pass made10457 calls with no runtime failures. At the
primary answer-mass threshold0.5,210 images were union-unavailable, with shared
disagreement fallback for both channels; the common-available subset had2390.
All108 paired selection configurations were frozen without reading test labels
and independently reconstructed before evaluation.

With development isotonic calibration and shared fallback, original versus
reworded all-pool error recall was8.47% versus7.97% at5% budget,14.82% versus15.32%
at10%, and27.90% versus27.40% at20%. Reworded-minus-original differences were
−0.50pp (95% CI[−1.74,0.76]),0.50pp [−1.12,2.16], and−0.50pp [−2.34,1.23].
All nine primary pool/budget error-recall intervals crossed zero: this does not
establish either improvement or equivalence. At all-pool10%, identity/shared
fallback gave−0.75pp [−1.64,0.13], while isotonic/common-available gave0.41pp
[−1.13,2.03]. These are exploratory pointwise prompt-cluster intervals, without
multiplicity correction, not a new confirmatory blind test.

Measured test question generation took3855.08s including the failed attempt;
visual scoring took860.44s. Their4715.53s incremental inference total excludes
inherited claim extraction, shared holistic scoring and loading. Visual generated
token counts were not recorded. Structural validation and numeric reconstruction
do not prove semantic equivalence: an earlier canary included an interpretive
top-view-to-style reformulation, and abstract claims were deliberately inherited.
Thus the supplement supports a bounded wording-sensitivity observation, not
full decomposition robustness or a superior replacement pipeline.

### 5.12 Cross-split prompt-similarity exclusion sensitivity

A post-reveal label-free text audit identified ten high-similarity development/test
pairs involving nine test prompt groups, including one whitespace/case-equivalent
pair. We froze two exclusions before computing their subset effects: remove the
equivalent group only, or remove all nine candidate groups. Original calibration,
target, alpha0.25 and failure-stratum rules were retained without new inference.
The remaining full pools contain2599/2590 images and803/799 large errors.

At10% full-pool budget, discrepancy recall is15.44/15.52% and combined recall
13.20/13.39%, respectively. Across all18 exclusion/pool/budget configurations,
combined recall remains below discrepancy. All methods and100random seeds are
reported rather than selecting a favorable configuration. The1890 metric rows,
54 observed paired comparisons and162 bootstrap metric intervals were independently
reconstructed. Full results are in `exploratory_prompt_similarity_results_v1.md`.
These exploratory exclusions do not erase possible calibration influence, prove
the remaining prompts semantically unrelated, or retroactively repair the original
near-duplicate isolation requirement. A prospectively isolated study remains
necessary for that stronger claim.

### 5.13 Fixed-pipeline metadata-unused follow-up

The separate2600-image follow-up contains765 large errors at the original
threshold>0.25. With a260-image budget, disagreement captures80 errors
(10.46% recall), complexity56 (7.32%), atomic-only101 (13.20%), discrepancy103
(13.46%), and combined102 (13.33%). Random recall averages10.12% across the100
frozen seeds. Common-error recall is1.76% for disagreement,15.85% for discrepancy,
and12.33% for combined, among511 common-error events.

The predeclared combined−discrepancy recall difference is−0.13pp with a95%
lexical-component bootstrap interval[−2.59,2.17]; captured error-mass fraction
difference is+0.12pp[−1.80,2.07]. These do not establish combined superiority or
equivalence. The secondary discrepancy−disagreement recall difference is+3.01pp
[−1.06,7.42] and mass-fraction difference+1.28pp[−1.82,4.53]. Secondary precision
differs by+8.85pp[0.86,17.59], but does not override uncertainty in the primary
recall/mass endpoints. Intervals are pointwise, without multiplicity correction.

The seen-generator pool has728 errors; at10% budget discrepancy/combined/
disagreement capture98/93/71. Dreamina has37 errors among100 images; its10-image
audit captures3/5/5 respectively. This small held-out pool is descriptive and
does not establish arbitrary-generator transfer. Atomic unavailability affects
258 images:230 from32 failed prompt groups and28 from four groups with no valid
frozen questions. These remain in the original proportional failure stratum.

Production costs are5200 holistic calls/904.15 measured inference seconds and
10296 additional atomic calls/814.66 seconds. Successful prompt-only generation
records add4109.93 seconds, a lower bound excluding failed-record timings.
Model loading, image preparation, validation, and scheduling are not included
in these sums; token counts across tokenizers do not certify equal compute.
No exact-cost superiority is asserted. Missing atomic rows contain105 of765
errors, underscoring why failure coverage cannot be silently discarded.

The original scoring job stopped after scoring because optional holistic
repeat/batch checks were absent but required by the output validator. A separate
short job measured first-sample repeats and first-two-sample batch checks using
the frozen scoring functions. New derivative artifacts retained all original
scores/timings; original failed-job evidence was preserved. Repeats differed
by0 and maximum batch differences were below2e−8; these small checks do not
establish full-dataset repeatability. The unchanged output validator then passed.
Check costs remain separate from production costs.

All8505 metric rows and18 paired component-bootstrap comparisons were
independently recomputed. Results and lineage are detailed in
`followup_results_2026-10-03.md`. This post-original-reveal study uses a declared
lexical isolation rule, not semantic certification, and does not repair the
original split or support a clean never-seen-label claim.

For the separate follow-up's primary10% pool, the unselected-image mean
absolute errors are0.1841 for disagreement,0.1814 for discrepancy and0.1812
for combined. Their point ordering need not match significant-error recall:
this continuous residual depends on captured error mass, not only event counts.
These residuals are descriptive, with no newly computed interval or superiority
claim; they do not replace the predeclared primary contrasts in Section5.13.

### 5.14 Post-reveal cached-resource acquisition comparison

A separately frozen post-reveal follow-up asks whether atomic acquisition is
more useful than one additional Qwen3.8-27B holistic judge under a common
measured acquisition-component cap. It keeps the original audited score,
0.25 error threshold, development calibrators and fixed combination weight
0.25.
The retained weight is not the retained ranking algorithm: the original
implementation combines within-pool available-stratum percentile ranks,
whereas this supplement uses raw calibrated signals, 0.25D + 0.75L.
The planned development-reference-percentile rule is a third definition.
The raw rule has not inherited the original rank rule's development validation.
Image order is frozen by SHA256 of seed6910 and sample ID; acquisition
and selection do not read human labels. All 2600 images are rerun, with
10462 atomic and 2600 extra holistic calls, no runtime failures, and all209
atomic-unavailable images retained. Historical/new extra-judge scores are
identical; atomic probability differences are below8e-8. Full first-token
logits are independently checked, and15 low-binary-mass calls are retained.

Two cached boundaries are distinguished: hot complete-image attempts and
load-plus-attempts. Each uses25/50/100% of the smaller full-channel cost.
Measured complete-prefix allocation stops at the first unaffordable image,
without skipping ahead; unavailable or unacquired scores fall back to original
disagreement. This differs from the original missing-stratum allocation and
does not replace the prereveal primary study. Native resolution differences
remain. The allocation is retrospective, not a tested live hard-budget
controller; diagnostic logits writing, container overhead, shared base scoring
and fresh question generation are outside these boundaries, not free costs.

For the fixed primary exploratory comparison (hot100%, all images,10% human
budget), the common cap is791.97 seconds. Atomic-combined finds115 of803
errors (14.32%) versus85 (10.59%) for extra-holistic-combined: +3.74 percentage
points (95% CI [0.71,6.93]). Captured error mass is12.40% versus10.43%,
a +1.97-point difference (95% CI [-0.10,4.01]); the second principal endpoint
does not establish improvement. In the held-out generator pool, recall differs
by +3.80 points (95% CI [-1.73,9.27]) and captured error mass by +3.80 points
(95% CI [-0.39,7.83]); transfer superiority is not established.
The secondary comparison against the original disagreement signal under the
new global allocation rule, which finds88 errors (10.96%), is +3.36 percentage points
(95% CI [0.64,5.90]). Atomic acquisition supplies1566 usable images versus2600
for the extra judge;1034 atomic-fallback images remain eligible for review.
The selected178 usable images contain84 errors and82 fallback images contain31.

The same-cost atomic-discrepancy-only selector also captures115 errors (14.32%)
and12.28% of error mass. A separately published post-hoc component diagnostic,
covering all54 frozen cells without changing the primary comparison, gives
combined-minus-component recall0.00 points (95% CI [-1.23,1.26]) and captured
error mass +0.12 points (95% CI [-0.69,0.96]) in the primary setting.
Thus the positive extra-judge contrast does not establish a combination benefit.
These are pointwise diagnostic intervals, not equivalence tests.

All54 cost/pool/human-budget cells, five selectors, four fixed contrasts and
usable/unavailable/unacquired strata are published, not only the favorable
setting. Lower caps and other budgets frequently have intervals crossing zero.
Intervals are marginal paired prompt-group bootstrap intervals (2000 draws,
seed6910), not multiplicity-adjusted simultaneous guarantees. Independent
cost-prefix, signal, endpoint and interval reconstruction passes22052 checks.

![All fixed cached-cost contrasts, including intervals that cross zero.](figures/matched_cached_resource_contrasts_2026-10-04.png)

The circled point is the fixed exploratory primary; all54 cells are shown.
This is evidence of possible cached-acquisition value in the existing pool,
not an independent confirmation, a full-production cost advantage, or a
repair of historical prompt isolation and decomposition semantics. The
original combined-versus-discrepancy conclusion remains unchanged. Detailed
lineage and cost limitations are in `matched_resource_results_2026-10-04.md`.

### 5.15 External development pilot and from-zero costs

We subsequently used GenAI-Bench [23] to examine the deployment boundary rather
than retune a selector until it improved. A prompt-component split assigned 322
prompts to development and 1,278 to a reserve whose rating values remain
unparsed. The pilot used one prompt from each of the first 64 frozen development
components and six generators, totaling 384 images. Existing three-person
holistic ratings were mapped by (mean minus 1)/4; the original 400-image
calibration and audited score Q were not refitted. This is an external
development test of old calibration, not a confirmed generator-transfer result.

There were 105 reference-relative errors at the fixed .25 threshold. At 38
review slots, global raw disagreement found 17 errors, atomic discrepancy 4,
extra-judge discrepancy 6, raw combined atomic 6, and raw combined extra 5.
Their captured-error-mass percentages were respectively 13.16, 9.62, 10.00,
9.97, and 8.92. Disagreement had the highest point estimates on both metrics at
all three budgets. Atomic discrepancy minus disagreement recall was -12.38
percentage points (95% paired prompt-cluster interval [-26.37, 0.00]); its
error-mass difference was -3.54 points ([-13.31, 4.59]). Neither contrast
establishes a two-metric improvement. These intervals use 64 clusters, 2,000
fixed-list resamples and seed 6910, without multiplicity adjustment.

The raw selector is not the original percentile selector. A post-result
diagnostic reused the unchanged original selector, alpha .25, available-stratum
percentiles and shared seeded failure-stratum slots. At the same 38 slots,
original disagreement, discrepancy and combination found 18, 5 and 3 errors.
The original ceiling rule instead gives 39 slots and the same error counts;
the raw pilot rounded to nearest. This diagnostic also failed to restore a
combination advantage, but is explicitly post-result development evidence.

Question generation succeeded structurally for 51 of 64 prompts and failed
for 13; all failed attempts remain charged. There were 306 available atomic
scores and 78 unavailable images; 72 scored images had incomplete question
coverage and were retained under the existing operational definition. Scoring
availability and parse success do not certify semantic correctness.

Measured on these same inputs, generation, the two holistic stages, atomic
scoring and extra scoring took 940.429, 66.614, 156.261, 153.797 and 162.513
process seconds. From-zero atomic acquisition adds generation plus scoring:
1,094.226 seconds versus 162.513 for the extra judge, a 6.733 ratio in the
actual separately loaded deployment. The shared baseline costs 222.875 seconds.
Nested call and group timers are not added again. Cached-question process
times alone do not demonstrate cheaper visual acquisition because model-load
and image-decode boundaries differ. We therefore do not automatically expand
this pipeline or reveal reserve ratings. Calibration transport, reference
constructs, omitted requirements and unknown training exposure remain possible
explanations, not isolated causes.

A post-result score-transport diagnostic found that 100 of the 105 large
reference-relative errors were under-scores and five were over-scores.
Mean Q was .4923 versus .6118 for the reference, giving signed bias -.1195
(64-prompt bootstrap interval [-.1519, -.0886]) and MAE .1735. All six
generators had negative mean bias. Spearman point correlations with absolute
error were .0566 for disagreement, .0073 for the full fallback-treated atomic
signal, and .0781 for the extra-judge signal; restricting to available atomic
scores gave -.0740 for atomic discrepancy. These observations do not isolate
calibration transport from reference constructs, prompt content or extraction
failures, and correlation over the entire pool is not a test of top-budget
effectiveness. We retain the original Q and selections rather than refit the
target to improve these outcomes. Aggregate diagnostics are in
`genai_score_transport_diagnostic_2026-10-05.json`.

A further post-result reference-spread diagnostic required Q to differ from
all three individual ratings by more than .25 in the same direction. Of the
105 mean-reference errors, 53 met this stricter requirement: 51 under-scores
and two over-scores. Among 131 images with identical ratings, 44 were large
errors, all satisfying the strict requirement. Thus reference disagreement
does not explain all observed under-scoring; conversely, the other 52 mean-reference
errors cannot be described as unanimously supported large deviations. Rater
agreement itself does not certify objective truth or identify a causal mechanism.
Without reselecting within this subset, the original 38-slot full-pool lists
captured five strict events for D, zero for L, five for E, one for raw combined
atomic and three for raw combined extra. This does not restore the atomic
signal's point-estimate advantage in this pilot, but no new paired interval or
corresponding continuous-mass comparison was computed. It is not a replacement
for the two primary endpoints or independent reserve confirmation. Input hashes,
all three fixed budgets and reference-spread strata are retained in
`genai_reference_spread_diagnostic_v2_2026-10-05.json`.

### 5.16 Whole-pool uniform-random supplement

The original random baseline fixes the missingness stratum, whereas the plan
also requested unrestricted whole-pool sampling. A post-reveal supplement
therefore sampled the entire pool without atomic-missingness quotas, using 100
seeds (6910--7009), three pools and three budgets in each study. These 900
selections per study do not replace the original frozen baseline or repair
prospective protocol compliance.

At the all-pool 10% budget, mean error recall was 9.7883% in the original study
and 9.9281% in the fixed-pipeline follow-up; mean captured error mass was
9.9223% and 9.9920%, respectively. Between-seed recall standard deviations were
0.9464 and 0.9242 percentage points. They measure randomized selection
variability on a fixed pool, not population confidence intervals or a
significance test for deterministic selectors. Uniform-sampling expected
recall and captured mass equal B/N; a finite seed average need not equal that
expectation exactly. All budgets and pools are retained in the two public
`uniform_random_*_aggregate_2026-10-03.json` files. This supplement does not
establish combined superiority over discrepancy alone.

### 5.17 Development-only semantic extraction policy

A separate development experiment compared the unchanged source-order template
with a semantic-policy revision on 16 development prompts. The first eight
informed policy construction; the additional eight were development checks,
not untouched confirmation. No image or human-score inspection was used in
this experiment. All 32 attempts passed structural validation, but direct
assistant review of prompts, claims and questions found surviving semantic
failures and new regressions. The revision removed some nonvisual provenance
claims yet treated file resolution as pixel-verifiable, omitted a photographic
style requirement, and turned airplane resemblance into a separate animal
requirement. Other failures involved ambiguous digits, conjunctions and
production-method claims unsupported by pixels.

The revision produced 96 questions versus 105 for the control; fewer questions
do not demonstrate better decomposition because useful intent may be omitted.
The two variants consumed 128 generation calls, 2,689.995 generation seconds
and 58,051 output tokens, including repair stages. These are recorded generation
measurements, not billed GPU hours. We rejected the revision for full-scale
replacement and preserved the original scores. This is a negative iterative
development result, not independent human semantic certification or an
estimated population extraction-error rate. Detailed cases and source boundaries
are in `extraction_semantic_policy_review_2026-10-04.md`.

### 5.18 Fresh-image single-reviewer diagnostic panel

A purpose-designed exploratory panel contains 12 prompts, six categories and
two seeds from each of FLUX.2 and Ming, totaling 48 images. The bilingual
requirement rubric, anonymous review order and two VLM scoring channels were
fixed before human answers. The reviewer completed all 336 judgments: 310 Yes,
21 No and five Uncertain. Image-equal-weight satisfaction bounds were
90.41--91.80% for FLUX.2 and 93.56--95.55% for Ming. These bounds represent
uncertain responses, not confidence intervals or general generator rankings.

Using the frozen normalized-Yes threshold >=.5, Qwen3.8 differed from five of
331 certain human judgments and Gemma4 from seven. Three certain judgments had
both judges agreeing with each other but differing from the reviewer; six had
judge disagreement. These condition-level differences are not the original
>.25 image-score error definition. No low-mass, undefined-probability or
nonbinary-output cases occurred, and no unfavorable cases were excluded.

A post-result joint table separated the direction of these shared differences:
all three were human No with both judges predicting Yes; none were human Yes
with both judges predicting No. Across the 331 certain conditions, the judges
agreed on 325 and disagreed on six. This supplies examples of shared omissions
relative to the reviewer, not causal proof or population prevalence. On the
three shared differences, normalized-Yes scores ranged from .8176 to .9994 for
Qwen and .9924 to approximately 1 for Gemma. These binary-token normalized
scores are not calibrated probabilities of judgment correctness; we therefore
do not describe the cases as established high-confidence errors. The joint
aggregate is retained in `fresh_joint_judge_diagnostic_2026-10-05.json`.

A post-human-result exploratory analysis first averaged image mismatch fractions
within each prompt and resampled the 12 paired prompts, rather than treating
336 conditions as independent. Qwen minus Gemma mismatch was -0.48 percentage
points (2,000 resamples, seed 6910; 95% interval [-2.68, 1.25]). Only two prompts
had nonzero differences in the pooled comparison. The interval crosses zero;
it does not establish superiority or equivalence. Uncertain human responses
remain outside the certain-answer comparison, and the interval does not model
reviewer uncertainty or adjust for multiple exploratory comparisons. The
single-reviewer, authored small panel supports diagnostic examples, not
population error prevalence, selector effectiveness or independent GenAI
transfer confirmation. No new calibration or model training was performed.

Both judges predicted Yes on all five uncertain human responses. Enumerating
all 32 hypothetical binary completions without changing the recorded answers
gave image-equal-weight mismatch ranges of 1.52--3.20% for Qwen and 1.99--3.68%
for Gemma. Their difference remained -.48 percentage points because each
completion added the same mismatch to both judges. This sensitivity does not
remove sampling uncertainty or certify that ambiguous requirements have a
definite binary truth. Public aggregate evidence is retained separately from
private reviewer identities and image-level answers.

## 6. Discussion

The strongest result is diagnostic. Two cross-family holistic judges agree on
most images, yet their agreement region contains roughly four fifths of large
errors. Disagreement is therefore a poor certificate for deciding which items
can safely remain automatic. This finding is consistent with general work on
dependent judge errors [6,9], but supplies a concrete T2I fixed-budget case.

On EvalMuse, holistic--atomic discrepancy is more useful than disagreement for
finding the largest errors in point estimates; the external development pilot
reverses that ordering. The EvalMuse benefit is not equivalent to declaring
the atomic evaluator correct. A discrepancy can arise because the holistic
score is wrong, the atomic score is wrong, calibration differs, or the two
represent different constructs. Its usefulness is empirical and threshold
specific.

The absence of established incremental benefit is informative. Development assigned positive
weight to disagreement, but disagreement is nearly uncorrelated with formal
absolute error. The lower original combined recall is consistent with dilution
of the discrepancy ranking, but does not demonstrate that causal mechanism. Other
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

The original development/test split is not prospectively near-prompt isolated:
a later lexical audit found cross-split similar prompts, including one
whitespace/case-equivalent case. Retrospective exclusion checks retain the
observed ordering but do not remove historical exposure or validate a repaired
formal test. The fixed-pipeline follow-up excludes lexical components touching
previously used prompts, yet was designed after the original results and after
the raw reference source had been audited. It therefore supplies bounded
post-original-reveal evidence, not untouched-label confirmation. Lexical and
image-hash screening also cannot certify complete semantic independence.

The formal study uses one dataset, one human-score construct, two holistic models,
and one atomic backend; the post-reveal supplement adds a second atomic backend.
Qwen3-VL and Gemma 3 were released after EvalMuse became
public; their disclosed training corpora are not sufficiently granular to rule
out exposure. The experiment therefore cannot be described as a clean
zero-shot audit.

The held-out analysis contains one generator. Prompt-cluster intervals quantify
sampling uncertainty in the observed pool, not variability over a population of
future generators. The atomic backend overlaps with holistic judge A, and 149
prompt groups fail strict question generation. The prompt-generation runtime is
a lower bound. No prereveal cost-matched extra-judge baseline or alternate
atomic backend exists in the formal experiment, limiting confirmatory
compute-fair and implementation-robustness claims. Post-reveal controls do not
repair that temporal limitation; their backend differences also depend on
calibration and fallback treatment. The post-reveal claim-to-question supplement
tests wording changes with extraction fixed, not full semantic decomposition
robustness. The separate development policy experiment in Section5.17 adds
documented semantic regressions, but not independent human certification or
full-distribution extraction robustness. Structural validity is not semantic proof.

The human scores are existing multi-rater dataset labels, so “10% budget” means
offline access to 10% of image-level aggregate labels, not one new annotation
operation per image. The 64-case failure review is exploratory and was performed
by one reviewer; it cannot establish a new multi-rater taxonomy or replacement
gold standard.

The external GenAI experiment is a development pilot rather than independent
reserve confirmation. Its reference-relative under-scoring cannot distinguish
calibration transport, score constructs, content differences and extraction
failures. The fresh-image panel likewise uses one reviewer and authored prompts;
its fixed requirements and condition-level discrepancies are not an independent
human overall-score test of the original acquisition task. Uncertain responses
remain uncertain, and normalized binary-token scores do not certify confidence
in correctness.

Finally, the public code and metadata licenses do not necessarily grant
redistribution rights for every generated image. Reproduction therefore
requires obtaining EvalMuse from its source and validating file hashes rather
than downloading images from this repository.

## 8. Reproducibility statement

The repository contains the frozen protocol, selection manifests, label-free
model outputs, aggregate formal results, analysis scripts, and deterministic
figure builders. Row-level human labels, completed review annotations, and
source images are intentionally excluded because of privacy and redistribution
constraints. A clean-clone audit rebuilt four aggregate tables and three
figures with byte-identical SHA-256 hashes; 111 public tests passed and three
private-input integration tests were explicitly skipped. The exact commands,
artifact hashes, software-boundary caveats, and expected private prerequisites
are recorded in `research/final_reproducibility_audit_2026-10-01.md`.

A subsequent clean GitHub checkout at4977162 includes the completed supplements
and prompt-similarity exclusion analysis:183 public tests passed and three
private-input tests were explicitly skipped;22 bibliography entries passed
citation coverage. This later audit did not repeat the historical byte-identical
figure/table rebuild or GPU inference. Its scope is recorded in
`research/prompt_sensitivity_checkout_audit_2026-10-02.md`.

The completed follow-up was additionally checked from GitHub revision d8f53af:
221 public tests passed and three private-input tests were skipped; with local
private inputs present all224 tests passed. Exact-byte artifact preservation
was required to prevent Git line-ending conversion from invalidating frozen
hashes. Clean-source freeze reconstruction checks945 selections, and a separate
private-label arithmetic check reproduces8505 metric rows and18 paired lexical
component intervals. Four published PNGs were again rebuilt byte-identically
from aggregates. These checks do not reproduce GPU inference or certify semantic
isolation; details are in `followup_reproducibility_audit_2026-10-03.md`.

Later public checkout81cea68 passed255 tests with three private-input skips
and independently rebuilt the entire lexical grouping and2600-image sample.
Additional upstream CSV and candidate-inventory byte preservation was required:
the earlier selection-input gates did not cover those upstream sampling inputs.
These repairs restore frozen bytes rather than change membership or outcomes.

For the external development pilot, the saved production outputs and private
development references were replayed through the CPU signal, measurement and
evaluation chain, reproducing five outputs byte-for-byte; commands and input
boundaries are in `genai_cpu_reproduction_2026-10-05.md`. The fresh human panel
was separately replayed from its original CSV, private identity mapping and
fixed judge outputs through summarization, paired bootstrap, allowlisted public
aggregation and uncertain-response sensitivity. All four outputs matched their
saved SHA-256 hashes; see `fresh_human_cpu_reproduction_2026-10-05.md`. These are
local saved-input reproductions, not independent GPU inference or self-contained
public-dataset releases. A public checkout alone lacks their private inputs.

## 9. Conclusion

In this frozen T2I audit, holistic judge agreement does not certify low
human-relative error. Holistic--atomic discrepancy has a higher observed
error-recall point estimate than disagreement at the primary review budget,
but neither the original study nor the fixed-pipeline follow-up establishes
an incremental benefit from the development-selected combined rule over
discrepancy alone. Intervals spanning zero do not establish equivalence or
absence of an effect. The follow-up is post-original-reveal evidence, not a
repair of the original prospective near-prompt isolation gap. Atomic extraction
adds inference cost, and incomplete historical cost records prevent an exact
matched-compute superiority claim. Audit selectors should be evaluated against
their strongest component and their full cost rather than justified by
consensus alone. The contribution is a bounded empirical diagnosis and a
reproducible negative result, not a universal solution to evaluator drift or
a demonstrated cost-effective replacement for human review. The external
development pilot additionally provides a negative transport and full-cost
boundary; it does not supply independent reserve confirmation or establish
that discrepancy is universally inferior.

## Acknowledgements

We thank HKUST ITSO for providing the HKUST SuperPOD computing facilities used
in this work.

## References

1. J. Hessel, A. Holtzman, M. Forbes, R. Le Bras, and Y. Choi. “CLIPScore: A Reference-free Evaluation Metric for Image Captioning.” *EMNLP*, 2021, pp. 7514–7528. doi:10.18653/v1/2021.emnlp-main.595.
2. Y. Hu, B. Liu, J. Kasai, Y. Wang, M. Ostendorf, R. Krishna, and N. A. Smith. “TIFA: Accurate and Interpretable Text-to-Image Faithfulness Evaluation with Question Answering.” *ICCV*, 2023, pp. 20406–20417.
3. J. Cho, Y. Hu, R. Garg, P. Anderson, R. Krishna, J. Baldridge, M. Bansal, J. Pont-Tuset, and S. Wang. “Davidsonian Scene Graph: Improving Reliability in Fine-grained Evaluation for Text-to-Image Generation.” *ICLR*, 2024. arXiv:2310.18235.
4. Z. Lin, D. Pathak, B. Li, J. Li, X. Xia, G. Neubig, P. Zhang, and D. Ramanan. “Evaluating Text-to-Visual Generation with Image-to-Text Generation.” *ECCV*, 2024. arXiv:2404.01291.
5. S. Han, H. Fan, J. Fu, L. Li, T. Li, J. Cui, Y. Wang, Y. Tai, J. Sun, C. Guo, and C. Li. “EvalMuse-40K: A Fine-Grained Benchmark with Comprehensive Human Annotations for Text-to-Image Generation Model Alignment Evaluation.” *AAAI*, 2026. doi:10.1609/aaai.v40i6.42458.
6. E. Hossain, N. Yousefi, and S.-N. Lim. “Agreement Overstates Evidence: Error Dependence in LLM Judge Consensus.” arXiv:2609.22512, 2026.
7. Z. Yang, Y. Hou, and X. Yang. “When the Judge Changes, So Does the Measurement: Auditing LLM-as-Judge Reliability.” arXiv:2607.08535, 2026.
8. A. Kamath, K.-W. Chang, R. Krishna, L. Zettlemoyer, Y. Hu, and M. Ghazvininejad. “GenEval 2: Addressing Benchmark Drift in Text-to-Image Evaluation.” arXiv:2512.16853, 2025.
9. E. Kim, A. Garg, K. Peng, and N. Garg. “Correlated Errors in Large Language Models.” *ICML*, 2025. arXiv:2506.07962.
10. D. Kumar, S. Tayebati, D. Naik, R. Krishnan, and A. R. Trivedi. “VLM Judges Can Rank but Cannot Score: Task-Dependent Uncertainty in Multimodal Evaluation.” arXiv:2604.25235, 2026.
11. H. S. Seung, M. Opper, and H. Sompolinsky. “Query by Committee.” *Proceedings of the Fifth Annual Workshop on Computational Learning Theory*, 1992, pp. 287–294.
12. J. Kossen, S. Farquhar, Y. Gal, and T. Rainforth. “Active Testing: Sample-Efficient Model Evaluation.” *ICML*, 2021, pp. 5753–5763.
13. J. Kossen, S. Farquhar, Y. Gal, and T. Rainforth. “Active Surrogate Estimators: An Active Learning Approach to Label-Efficient Model Evaluation.” *NeurIPS*, 2022. arXiv:2202.06881.
14. J. Ruan, X. Pu, M. Gao, X. Wan, and Y. Zhu. “Better than Random: Reliable NLG Human Evaluation with Constrained Active Sampling.” *AAAI*, 2024, pp. 18915–18923. doi:10.1609/aaai.v38i17.29857.
15. A. Unell, N. Dullerud, N. Boneh, M. Jagadeesan, T. Hashimoto, N. Shah, and S. Koyejo. “Metric Match: A Subset Selection Approach to Evaluating LLM Judge Reliability.” arXiv:2606.15029, 2026.
16. I. Chatzi, E. Straitouri, S. Thejaswi, and M. Gomez Rodriguez. “Prediction-Powered Ranking of Large Language Models.” arXiv:2402.17826, 2024.
17. M. Gao, A. Sicilia, and W. Shi. “Which Metrics Save the Most Human Annotation? Prediction-Powered Evaluation and Meta-Evaluation.” arXiv:2608.26638, 2026.
18. M. Chen, Z. Zhang, C. Zhao, M. Chen, W. Jiang, T. Jiang, J. Zhuo, Y. Tang, Q. Xiao, J. Zhang, and Q. Xu. “FailureAtlas: Mapping the Failure Landscape of T2I Models via Active Exploration.” arXiv:2509.21995, 2025.
19. X. Yin, C. Xu, S. Mao, W. Guo, and W. Cai. “DefaultShift: Auditing Semantic Default Shift in Accelerated Text-to-Image Models.” arXiv:2608.21784, 2026.
20. S. Abdel Magid, G. Guo, E. Tureci, A. Dharmasiri, V. V. Ramaswamy, H. Pfister, and O. Russakovsky. “Bias at the End of the Score.” *CVPR*, 2026, pp. 24460–24470.
21. C. Zavattari, A. Tommasi, and G. Prencipe. “One Human, N Agents: Audit-Budget Allocation for LLM Agent Fleets under Miscalibrated, Correlated Confidence.” arXiv:2607.28317, 2026.
22. H. Liu, H.-T. Wu, and Y. Fang. “Auditing and Repairing LLM-as-Judge Failures in a Production Text-to-SQL Pipeline.” arXiv:2609.30290, 2026.
23. B. Li, Z. Lin, D. Pathak, J. Li, Y. Fei, K. Wu, T. Ling, X. Xia, P. Zhang, G. Neubig, and D. Ramanan. “GenAI-Bench: Evaluating and Improving Compositional Text-to-Visual Generation.” arXiv:2406.13743, 2024.
