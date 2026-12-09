---
title: "Human Alignment and Budgeted Auditing in Text-to-Image Evaluation"
subtitle: "An Independent GenEval2 Reproduction and an Empirical Study of Audit Limits"
author: "Zhengyi Zhao"
date: "Research manuscript | 8 November 2026"
lang: en
---

## Abstract

Text-to-image benchmarks rely on automatic judges whose agreement with human assessment may change as generators and evaluation protocols change. We investigate how independently reproducing GenEval2 can inform the design of continued human auditing. Our study connects a legacy discrepancy-based audit program with a controlled GenEval2 evaluation, while separating score ranking, judge-error discovery, and benchmark-mean estimation. On 96 images from the original GenEval, automatic acceptance underestimates a single reviewer's acceptance by 10.42 percentage points, but generator contrasts do not establish a temporal worsening pattern. On 128 independently evaluated GenEval2 images, geometric-mean Soft-TIFA achieves AUROC 0.982 versus 0.952 for holistic VQAScore. This advantage is conditional: removing 15 interface-linked annotation cases changes the method ordering, and a second judge does not establish the hypothesized generator-dependent drift interaction. High ranking agreement also leaves residual judge-reference disagreements. At a 13-image audit budget, an uncalibrated holistic-atomic score gap finds 11 of 21 disagreements for the primary judge, versus seven for inter-judge disagreement; the paired recall difference remains uncertain. Post hoc controls show that a simpler directional rule can match or exceed its discovery count. Moreover, discovery gains do not imply accurate score correction. At seven reviews per generator, a fixed targeted-plus-random estimator increases exact macro mean-squared error by 74.82% relative to uniform residual correction. Retrospective precision planning and conservative label-free guarantees require substantially different budgets. These results provide a partial independent reproduction and an empirical account of when atomic information helps auditing, when it fails to transfer, and why reliable benchmark maintenance requires an explicit estimand, sampling design, and precision target.

**Keywords:** text-to-image evaluation; GenEval2; benchmark drift; human auditing; Soft-TIFA; finite-population estimation.

## 1. Introduction

An automatic evaluation score is useful only insofar as it continues to measure the property for which researchers use it. In text-to-image generation, the measurement chain includes a prompt set, generated images, a visual judge, answer interpretation, score aggregation, and a human reference protocol. A better generator can expose weaknesses in any part of this chain. An apparently unsaturated benchmark may therefore reflect a judge's limitations rather than unresolved generation failures.

GenEval introduced object-focused evaluation of properties including counts, colors, and spatial relations [1]. GenEval2 subsequently examined benchmark drift and proposed a more compositional prompt set together with Soft-TIFA [2]. Its motivation includes automatic underestimation that can conceal human-assessed saturation. This motivates an operational question beyond reproducing a favorable average score: after deploying an improved evaluator, how should a researcher use a limited human review budget to detect remaining mismatches and estimate the benchmark quantity of interest?

Our earlier research addressed human-on-demand auditing. It compared disagreement between two holistic judges with discrepancy between holistic and atomic assessments. Two judges can share a mistake, so agreement alone need not identify the images most worth reviewing. However, atom-level information has acquisition costs, can be missing or semantically incomplete, and need not transfer across benchmarks. The present study connects that program to GenEval2 using the same images, questions, and human references for alignment evaluation and subsequent auditing.

We distinguish three tasks throughout. **Alignment evaluation** asks whether a score ranks images in accordance with a human reference. **Error discovery** asks which images contain a fixed judge's disagreements with that reference. **Score estimation** asks how accurately reviewed labels recover a finite pool's human mean. A method can perform well on one task and poorly on another. In particular, low scores may correctly identify poor generations without identifying judge errors, and targeted error discovery may leave too little randomized coverage for precise mean estimation.

We ask four research questions. RQ1: How far can the original GenEval and GenEval2 evaluation procedures be independently reproduced, and what evidence of automatic-human mismatch appears? RQ2: How do Soft-TIFA's ranking gains depend on judge, generator source, task composition, and annotation protocol? RQ3: Can holistic-atomic discrepancy discover residual disagreements under a limited review budget, and does its value survive simple controls and representation changes? RQ4: Does targeted auditing improve benchmark-mean estimation, and what review budget is needed for a stated precision target?

Our contributions are empirical. First, we document a partial independent reproduction with explicit reference, implementation, and statistical boundaries. Second, we connect historical audit experiments to a same-pool GenEval2 comparison, including unfavorable transfer and mechanism controls. Third, we evaluate fixed design-unbiased correction schemes and distinguish retrospective variance-based planning from label-free sufficient guarantees. We do not introduce a new Soft-TIFA variant, a new estimator, or a general solution to benchmark drift. The value of the study is the evidence connecting these tasks, including the conditions under which a plausible audit strategy fails.

## 2. Related work

**Compositional evaluation.** GenEval [1] uses object-centered checks, while TIFA [3] evaluates prompt faithfulness through question answering. Davidsonian Scene Graphs [4] address question coverage and dependency consistency. VQAScore [5] instead uses the likelihood of an affirmative holistic answer. GenEval2 [2] provides a setting in which hard question matching, soft arithmetic aggregation, and soft geometric aggregation can be compared on shared primitive questions. We evaluate those fixed methods rather than presenting atomic decomposition as our invention.

**Human-reference datasets and transport.** EvalMuse-40K supplies overall and fine-grained alignment annotations [7]. GenAI-Bench provides compositional prompts and human evaluations of generated outputs [6]. We use subsets from these resources in the historical audit program. Their reference scales and sampling units differ from the binary all-conditions-satisfied reference in our GenEval2 study. Consequently, an error threshold or calibrated discrepancy from the former cannot be transferred to the latter merely by keeping its name.

**Selective evaluation and model-assisted inference.** Active Testing explicitly studies selective acquisition of evaluation labels and the resulting sampling bias [8]. Prediction-Powered Inference combines predictions with labeled correction for statistical inference [9]. These works motivate separating acquisition utility from estimation validity. Our correction experiment uses a conventional finite-population difference estimator with an explicitly randomized remainder; it does not benchmark the full family of active-testing or prediction-powered estimators. We use standard concentration results for sampling without replacement [10] for conservative intervals. Our negative results concern the fixed designs evaluated here, not an impossibility result for model-assisted evaluation.

## 3. Study design and reproduction scope

### 3.1 Evidence sets and reference constructs

Table 1 separates the evidence sets. The GenEval2 core uses 64 prompts, eight at each official atomicity level from three to ten, and one image per prompt from each of SDXL and Qwen-Image. It contains 128 images and 940 primitive questions. Two later challenge cohorts each contain 28 images and 176 questions. A second visual judge is evaluated on the original 128 images without acquiring new human labels.

**Table 1. Evidence sets.** Counts describe distinct images within each row. Replays and alternative judges do not add images or reviewers. Legacy and binary-reference studies are analyzed separately.

| Evidence set | Images | Grouping | Reference and role |
|:--|--:|:--|:--|
| Original GenEval audit | 96 | 24 prompts, four sources | One reviewer's whole-image acceptance |
| GenEval2 core | 128 | 64 prompts, two sources | One reviewer, whole and 940 atomic answers |
| GenEval2 challenge development | 28 | 14 prompts, seven paired templates | Same reviewer, 176 atomic answers |
| GenEval2 challenge reserved objects | 28 | 14 prompts, seven paired templates | Same reviewer, 176 atomic answers |
| Legacy EvalMuse formal study | 2,600 | Prompt groups; 400 development images separate | Existing continuous human alignment reference |
| Legacy fixed-pipeline follow-up | 2,600 | A different pool | Existing continuous human alignment reference |
| Legacy external GenAI development | 384 | 64 prompts, six generators | Existing 1-5 ratings, rescaled to [0,1] |
| Legacy newly reviewed panel | 48 | 12 prompts, two seeds, two generators | One reviewer, 336 atomic judgments |

The original GenEval audit contains 24 images each from historical SD-v2, historical IF-XL, SDXL, and Qwen-Image sources. It balances six categories with four prompts per category. Its reference is whole-image acceptance under the original task rules. The GenEval2 reference instead requires every official primitive condition to hold. In particular, the official question list can test the exact-one interpretation of an indefinite article even though that article does not increase the reported atomicity [11]. We do not treat a change in reference construct as evidence of temporal drift.

All new GenEval and GenEval2 human labels come from **one actual reviewer**. CSV and JSON exports are two representations of that person's answers, not independent annotations. For GenEval2, whole-image and atomic questions were visible together, and selecting whole-image satisfaction could populate all atomic answers with satisfaction. The core contains 15 recorded bulk-fill events; development and reserved challenge cohorts contain 12 and ten, respectively. We report a core sensitivity analysis excluding the 15 affected images. Agreement between whole-image and all-atomic labels is not an independent validation of the reference.

Image identities and machine results were concealed in the review interface. Nevertheless, simultaneous question visibility and linked answers limit the independence of elicitation. The study cannot estimate inter-reviewer reliability, and its intervals do not account for unobserved reviewer variation.

### 3.2 What was reproduced

We pin the GenEval2 repository to commit `a6e82d2` and retain the public question definitions, answer aliases, hard matching, and soft aggregation. The primary newer judge is Qwen3-VL-8B-Instruct, revision `0c351dd`. The earlier-judge comparison uses Qwen2.5-VL-7B-Instruct, revision `cc59489`. For each judge, the core entails 128 holistic and 940 primitive queries. The original GenEval evaluation retains its detection, color, and threshold logic, with a cluster-compatible runtime rather than the original bitwise-identical environment.

This is an **independent partial reproduction**: the procedures, selected prompt strata, and within-study comparisons are executable and audited, but the experiments do not reproduce the full authors' image pool, human study, or headline numerical table. The public repository entrances inspected for this study did not provide the complete authors' generated-image and human-label package needed for an exact data-level replay. That observation is limited to the inspected resources, not a claim that no such resources exist elsewhere.

The earlier and newer judge runs hold images, questions, candidate aliases, and references fixed. They retain native configuration differences, including repetition penalties of 1.05 and 1.0 and processor behavior. They therefore compare operational judge configurations; they do not isolate training era, parameter count, or weights as a causal intervention. Public model release order is not a training-data cutoff or evidence of exposure to a generator's outputs.

### 3.3 Scores, estimands, and statistical units

For image \(i\), let \(p_{ij}\) denote judge \(j\)'s holistic affirmative-answer score, \(h_{i\ell j}\) its hard match for primitive question \(\ell\), and \(s_{i\ell j}\) its correct-answer probability mass. With \(m_i\) questions, the implemented scores are

\[
T_{ij}=\frac{1}{m_i}\sum_{\ell=1}^{m_i}h_{i\ell j},\qquad
AM_{ij}=\frac{1}{m_i}\sum_{\ell=1}^{m_i}s_{i\ell j},\qquad
GM_{ij}=\left(\prod_{\ell=1}^{m_i}s_{i\ell j}\right)^{1/m_i}.
\]

The official implementation sums candidate first-token masses rather than evaluating complete answer-string probabilities. We retain that behavior as the primary implementation and separately check deduplicated single-token candidates. Soft scores are useful ranking quantities, not established calibrated probabilities that every condition holds. GM is not a joint-probability calculation based on independent atoms.

Let \(H_i\) be the binary reference. GenEval2 uses the conjunction of the reviewer's atomic answers. Alignment is measured by AUROC, with undefined single-class cases left undefined. For an automatic binary decision \(A_i\), we define signed bias as \(b=\overline A-\overline H\): negative values indicate underestimation. This sign is the reverse of the human-minus-automatic convention sometimes used in drift discussions. We always name the convention.

For core uncertainty analyses, 2,000 paired bootstrap replicates resample 64 prompt clusters with replacement, retaining both generator images, both judges, and all methods together; seed 6910 is fixed. The original GenEval bootstrap resamples the 24 prompt clusters within six category strata. Questions are not treated as independent images. Intervals are exploratory percentile intervals, without simultaneous multiplicity guarantees. Invalid single-class AUROC replicates are counted explicitly rather than replaced by zero or silently redrawn.

The audit and correction studies were designed after existing human labels and alignment results were known. Their later protocols fix comparisons and calculations, but cannot turn reused data into prospective confirmation. The historical formal audit has its own earlier freeze and a subsequently discovered split limitation, described in Section 5.

## 4. Independent reproduction results

### 4.1 Original GenEval: underestimation without an established temporal pattern

Across 96 images, automatic acceptance is 61/96 (63.54%) and human acceptance is 71/96 (73.96%). There are 59 true positives, 23 true negatives, two false positives, and 12 false negatives. Thus, agreement is 85.42% and \(b=-10.42\) percentage points (pp). Table 2 shows why aggregate bias is insufficient: historical SD-v2 has zero net bias while containing two false positives and two false negatives.

**Table 2. Original GenEval audit.** Each source has 24 images. FP and FN refer to disagreement with the single-reviewer reference, not adjudicated ground truth.

| Source | Automatic pass | Human pass | FP | FN | Bias, pp |
|:--|--:|--:|--:|--:|--:|
| Historical SD-v2 | 12 | 12 | 2 | 2 | 0.00 |
| Historical IF-XL | 15 | 19 | 0 | 4 | -16.67 |
| SDXL | 13 | 16 | 0 | 3 | -12.50 |
| Qwen-Image | 21 | 24 | 0 | 3 | -12.50 |

The Qwen-minus-SD-v2 bias contrast is -12.50 pp, with a paired interval [-29.17, 4.17]; Qwen-minus-IF-XL is +4.17 pp [-12.50, 20.83]. Both cross zero and their point directions differ. This subset supports an evaluator-human mismatch with net underestimation, but does not establish that underestimation worsens with generator era. Conversely, wide intervals do not establish equivalence or absence of drift. Qwen's 24/24 human acceptance is a property of this selected local subset, not evidence that the complete benchmark is saturated.

Machine intermediates attribute the 12 false-negative decisions to seven color checks, four missing required-object detections, and one count under-detection. All three false negatives in the position category arose through missing-target detection. Calling these three cases failures of geometric reasoning would misidentify the pipeline stage responsible. No detailed human notes justify assigning a visual cause to the two false positives.

### 4.2 GenEval2: conditional reproduction of soft-aggregation gains

The core reference contains 24 accepted images and 104 rejected images: SDXL contributes two accepted images out of 64, and Qwen-Image contributes 22. The reviewer marks 585/940 primitive conditions satisfied. Table 3 compares fixed methods with the newer judge.

**Table 3. GenEval2 core AUROC with Qwen3-VL.** The SDXL subset contains only two positives. Scores are ranking statistics, not classification accuracy or calibration estimates.

| Method | Pooled, 128 images | SDXL, 64 images | Qwen-Image, 64 images |
|:--|--:|--:|--:|
| Holistic VQAScore | 0.952324 | 0.838710 | 0.937229 |
| Hard TIFA | 0.968550 | 0.907258 | 0.964286 |
| Soft-TIFA AM | 0.972356 | 0.927419 | 0.968615 |
| Soft-TIFA GM | 0.981971 | 0.935484 | 0.981602 |

GM minus VQAScore is 0.029647 [0.003700, 0.066906]. GM minus hard TIFA is 0.013421 [-0.004005, 0.037632], and GM minus AM is 0.009615 [-0.005134, 0.029814]. Thus, the core provides a favorable within-pool comparison with holistic scoring, while not resolving the other two increments. Pooled AUROC can also exploit source differences; it should not replace the generator-specific results.

Excluding the 15 bulk-fill cases leaves 113 images with nine positives and 104 negatives. VQA, hard TIFA, AM, and GM AUROCs become 0.961538, 0.981838, 0.979701, and 0.978632. All three paired GM-increment intervals now cross zero. The remaining 62 SDXL images are all negative, so within-SDXL AUROC is undefined. This sensitivity neither proves that the linked interface caused bias nor validates the excluded reference as superior. It demonstrates that the favorable main ordering depends on the annotation and sample composition.

The human all-conditions pass counts across atomicities three through ten are 5, 7, 3, 2, 1, 3, 2, and 1 out of 16 images per level. Condition satisfaction varies by skill: objects 277/314, attributes 129/202, counts 139/314, positions 34/100, and verbs 6/10. The verb result comes from only five prompts. More conjuncts create more ways for whole-image satisfaction to fail; these observational counts do not isolate a causal complexity effect and are not strictly monotonic.

### 4.3 Primitive failures and challenge cohorts

For the newer judge, primitive hard matching yields 49 false positives and 36 false negatives, affecting 56 core images. One human-rejected image passes every machine primitive check. A diagnosed count case assigns approximately 0.986 probability mass to an incorrect primitive answer and receives GM approximately 0.992. Soft aggregation cannot repair a confidently wrong visual primitive merely by replacing hard matching with probabilities.

The development challenge cohort has 12 human-positive and 16 human-negative images. VQA, hard TIFA, AM, and GM AUROCs are 0.989583, 0.968750, 0.979167, and 0.963542, respectively. The reserved-object cohort has ten positives and 18 negatives, with AUROCs 1.000000, 0.994444, 1.000000, and 1.000000. Primitive errors remain: 17 in development and 30 in the reserved cohort, but neither contains a human-rejected image that passes every machine primitive check.

These challenge cohorts do not establish a useful new discriminatory benchmark. Their near-ceiling image-level rankings and small sample sizes leave little room for stable method comparisons. Reserving objects while reusing templates also does not create template-independent confirmation. We retain these as informative negative results and do not pool their AUROCs with the core. The reviewer's explicit confirmation that a development image depicts two croissants is preserved rather than relabeled to fit a desired failure pattern.

### 4.4 A matched second judge does not identify anti-drift effects

On the same 128 images, the earlier Qwen2.5-VL judge obtains pooled VQA/TIFA/AM/GM AUROCs of 0.914663/0.936498/0.961138/0.985176. Its paired GM gains are 0.070513 [0.032049, 0.116911] over VQA, 0.048678 [0.017628, 0.089651] over TIFA, and 0.024038 [0.006601, 0.048270] over AM. Atomic soft aggregation therefore has a favorable ranking comparison for this judge as well, but this does not itself establish protection against drift.

We examine the prespecified interaction

\[
I_j=(\mathrm{AUROC}_{GM}-\mathrm{AUROC}_{VQA})_{\mathrm{Qwen\ source}}
\; - \;
(\mathrm{AUROC}_{GM}-\mathrm{AUROC}_{VQA})_{\mathrm{SDXL\ source}}.
\]

It is -0.089548 [-0.394477, 0.168300] for the earlier judge and -0.052402 [-0.231027, 0.075266] for the newer judge. Their difference is -0.037146 [-0.242610, 0.116557]. These contrasts have 1,766 valid replicates; 234 omit all SDXL positives. Moreover, VQAScore's source-specific point AUROC is higher on Qwen-Image than SDXL for both judges. The anticipated decline on the newer-generator source is not observed in this pool.

The earlier judge makes 97 primitive disagreements, compared with 85 for the newer judge, despite its slightly higher pooled GM AUROC. Ranking quality, local primitive accuracy, and generator-dependent robustness are distinct properties. The experiment supports conditional alignment gains but provides no direct evidence that those gains solve temporal benchmark drift.

![Figure 1. Matched-judge GenEval2 evaluation. Images, questions, and human references are shared. Source-specific estimates and generator interactions expose uncertainty obscured by pooled AUROC. Native judge configuration differences remain.](figures/manuscript_geneval2_audit_2026-11-08_judges.svg){#fig-judges}

## 5. Connecting the historical human-audit program

### 5.1 Definitions and original formal comparison

The historical study audits a different, continuous-score target. Let calibrated holistic scores be \(s_{i1},s_{i2}\), their mean \(q_i\), and the existing human reference \(y_i\in[0,1]\). Define absolute error \(e_i=|q_i-y_i|\), a large-error indicator \(E_i=\mathbf{1}[e_i>0.25]\), and disagreement \(D_i=|s_{i1}-s_{i2}|\). A development-fitted map \(g\) converts an atomic mean \(a_i\) to the holistic scale, yielding discrepancy \(L_i=|q_i-g(a_i)|\). Error recall is the selected share of large errors; error mass is the selected share of total absolute error, including errors below 0.25.

The formal EvalMuse study uses 400 development images for calibration and rule selection, followed by 2,600 formal images with 803 large errors. Qwen3-VL-8B and Gemma-3-12B provide the holistic channels. Atomic evaluation is unavailable on 209 images; all methods retain those images and receive the same 21 of 260 primary-budget slots in that stratum. The original implementation ranks available-stratum within-pool percentiles, using a combination weight of 0.25 on D and 0.75 on L. This differs from the originally planned development-reference percentile definition. Scores and formal selection identities were frozen before formal label reveal.

At 260 reviews, D finds 88/803 errors (10.96% recall), L finds 124 (15.44%), and their combination finds 106 (13.20%). Their error-mass coverage is 10.68%, 12.59%, and 11.76%, respectively. Combination minus L is -2.24 pp [-4.54, 0.13] in recall and -0.82 pp [-2.40, 0.84] in mass. Combining channels does not establish an improvement over the stronger component.

A later text audit identifies ten highly similar cross-split prompt pairs affecting nine test groups, including a whitespace/case-equivalent pair. Retrospective exclusions retain the observed ordering, but cannot restore prospective near-duplicate isolation. We preserve this limitation for all conclusions using that calibration. The observation that 79.2% of large errors lie in the low-disagreement region motivates auditing agreement, but a separately defined strict shared error itself contains a low-disagreement constraint. Its 523 occurrences are not independent evidence that disagreement and error are uncorrelated.

### 5.2 Follow-up, transport, and resource evidence

A different 2,600-image fixed-pipeline follow-up contains 765 large errors. D/L/combined recall is 10.46%/13.46%/13.33%. Combination minus L is -0.13 pp [-2.59, 2.17] in recall and +0.12 pp [-1.80, 2.07] in mass. This is post-reveal evidence on another pool, not a paired temporal deterioration experiment. An additional-judge comparison on the original images increases D recall from 10.96% to 12.08%, a difference of +1.12 pp [-1.93, 4.20]; it does not run the complete additional-judge L pipeline.

In a cached-acquisition comparison with 260 reviews and a measured hot-component cap of 791.97 seconds, an atomic combination finds 115/803 errors, an extra-holistic-judge combination finds 85, and D finds 88. Atomic combination minus extra-judge combination is +3.74 pp [0.71, 6.93] in recall, but +1.97 pp [-0.10, 4.01] in mass. Against the atomic L component, the combination finds the same 115 errors. The comparison is a replay using measured acquisition prefixes, excludes question generation from this hot-cost definition, and does not implement a real-time budget controller. Equal calls would also be misleading: the complete channels involve 10,462 atomic questions versus 2,600 extra holistic queries.

Transport is unfavorable in the external GenAI development pilot. On 384 images from 64 prompts and six generators, a fixed 38-review budget finds 17/105 large errors with raw D, four with L, and six with their atomic combination. Reusing the original percentile definition yields 18/5/3, so changing score representation does not rescue the combination. L minus D is -12.38 pp [-26.37, 0.00] in recall and -3.54 pp [-13.31, 4.59] in mass. These intervals do not justify a universal ranking of selectors, but the favorable original-pool point ordering does not transport.

The external mean score is 0.4923 against human mean 0.6118, with bias -0.1195 [-0.1519, -0.0886]. Of 105 large errors, 100 are underestimates. A sensitivity requiring all three existing raters to support the same-direction large deviation retains 53 errors, 51 underestimates; the original-percentile D/L/combination captures five/zero/one at 38 reviews. This reduces, without eliminating, an explanation based solely on rater spread. Causes such as semantic question coverage, calibration transport, or visual judging are not experimentally isolated.

Full incremental acquisition costs in this deployment are 1,094.226 seconds for the atomic channel and 162.513 seconds for the extra holistic channel, a ratio of 6.733. Question generation succeeds structurally for 51/64 prompts; 78 images lack atomic evaluation and 72 scored images have incomplete coverage. Missingness and failures remain in the comparison. The unused reserved prompt pool was not parsed, scored, or confirmed, so this pilot is external development rather than independent confirmation.

A separate 48-image, single-reviewer panel contains 336 primitive judgments: 310 Yes, 21 No, and five uncertain. Three human-No cases receive Yes from both machine judges. The two judges' error-rate difference is -0.48 pp [-2.68, 1.25], insufficient to rank them. This panel illustrates shared omissions while retaining reference uncertainty; it is not added to the historical image-level denominator.

These studies justify bringing discrepancy into GenEval2 as an audit hypothesis. They also rule out importing the original L result as an already validated, portable solution. A same-pool experiment is required to connect reproduction and auditing without mixing targets.

## 6. Same-pool GenEval2 error discovery

### 6.1 Fixed targets and acquisition rules

We audit each judge's official hard whole-image answer against the core reference, \(E_{ij}=\mathbf{1}[A_{ij}\ne H_i]\). The earlier judge is the primary target, with 20 false positives and one false negative; the newer judge is a secondary target, with 14 false positives and three false negatives. The judges agree on 116 hard decisions and share 13 reference disagreements.

The primary budget is \(B=\lceil0.10\times128\rceil=13\), with seven and 26 reviews as sensitivity budgets. We compare inter-judge disagreement \(D_i=|p_{i,early}-p_{i,recent}|\), low holistic score, low GM, raw gap \(G_{ij}=|p_{ij}-GM_{ij}|\), and a gap between the within-pool midranks of those scores. The raw gap is **uncalibrated** and is not the historical calibrated L. Midranks are normalized by \((rank-1)/(N-1)\); ties use the mean rank. Selection ties use a fixed SHA-256 order based on seed 6910 and sample identity. Machine features and selection manifests are generated separately from the human-reference evaluation stage.

Bootstrap replicates resample prompts, recompute ranks, and reselect the budget on the replicated pool. They do not merely reevaluate the original selection list. This matters because list composition is part of the acquisition procedure being evaluated.

### 6.2 Discovery improves conditionally, not uniformly

**Table 4. Error discovery at 13 reviews.** Shared disagreements are the same 13 images for both targets. Random rows are analytic expectations, not observed integer counts.

| Selection rule | Earlier target: found / 21 | Newer target: found / 17 | Shared found, earlier / newer |
|:--|--:|--:|:--|
| Inter-judge disagreement D | 7 | 3 | 0 / 0 |
| Low holistic score | 0 | 0 | 0 / 0 |
| Low GM | 0 | 0 | 0 / 0 |
| Raw holistic-atomic gap | 11 | 12 | 6 / 10 |
| Midrank gap | 5 | 2 | 4 / 2 |
| Uniform random expectation | 2.13 | 1.73 | 1.32 / 1.32 |

For the primary target, raw-gap recall is 52.38% versus 33.33% for D: a difference of +19.05 pp [-3.57, 50.00]. The primary comparison therefore remains uncertain. The secondary target difference is +52.94 pp [26.06, 76.48]. Raw gap exceeds low-GM recall by +52.38 pp [38.71, 80.00] and +70.59 pp [50.00, 88.89], respectively. We do not replace the primary comparison with the more favorable secondary one.

Low GM and low VQA spend all 13 slots on SDXL images. Those images can be genuinely poor generations and correctly rejected by the judge. Selecting them is sensible for finding generation failures but ineffective here for finding judge-reference disagreements. This is a direct demonstration that alignment and error discovery have different objectives.

Excluding bulk-fill cases leaves 113 images and budgets of 12. Raw gap finds 11/20 earlier-target errors versus seven for D, a recall difference of +20.00 pp [-4.55, 47.37]. It finds 12/16 newer-target errors versus three for D, a difference of +56.25 pp [26.67, 81.82]. The main uncertainty remains. These are reference-relative errors, not independent adjudications of visual truth.

![Figure 2. Budgeted discovery on the GenEval2 core. Raw gap enriches reference disagreements but its primary increment over disagreement is uncertain. Random bars are expectations. Midrank sensitivity and the shared-error counts in Table 4 prevent treating all discrepancy definitions as equivalent.](figures/manuscript_geneval2_audit_2026-11-08_discovery.svg){#fig-audit}

### 6.3 Mechanism controls limit the methodological claim

The raw and midrank top-13 lists overlap on only six images for the earlier target and two for the newer target. The midrank-only images all receive a whole-image hard No, and most are already reference-consistent. Ranking away absolute score distances changes which kind of case is selected. This does not by itself identify a calibration defect.

We then add explicitly **post-result** controls. Prioritizing whole-image hard Yes and then sorting GM upward finds 13 earlier-target and 12 newer-target errors, compared with raw gap's 11 and 12. A hard whole-versus-all-atoms conflict rule finds seven and 11. These controls are not prospectively validated alternatives, but they show that the data do not establish independent value for the raw-gap formula. Directional inspection of holistic acceptance with atomic reservations explains much of its observed enrichment.

Candidate-token sensitivity leaves raw-gap and midrank lists unchanged at both main pool budgets, despite small GM changes. Question count differs from official atomicity on 78/128 images, but pooled question-count/raw-gap correlations are only -0.072 and +0.017 for the two judges; these are descriptive, not causal controls. Exactly one of 104 human-negative images fails only a singleton-count condition, whereas 78 contain non-count failures. The article-to-exact-one construct cannot explain most observed false positives. At the same time, the linked single-reviewer protocol prevents claiming that every discovered discrepancy is a judge mistake against an independent reference.

## 7. From finding disagreements to estimating benchmark scores

### 7.1 A fixed finite-population correction design

For each generator source separately, let \(q_i\) be a known automatic score and \(\theta=N^{-1}\sum_i H_i\) the fixed pool's human mean. We evaluate the original GenEval's binary score and both GenEval2 judges' VQA and GM scores. The primary version is the newer judge's GM. Corrections do not train a new image scorer or fit a probability calibrator.

Choose a fixed targeted set \(T\) of size \(k\), then uniformly sample \(r=B-k\) images without replacement from the remaining set \(U\), of size \(M=N-k\). With residual \(z_i=H_i-q_i\), use

\[
\widehat\theta=\overline q+\frac{1}{N}\left[\sum_{i\in T}z_i+
\frac{M}{r}\sum_{i\in R}z_i\right],\qquad R\subset U.
\]

For fixed \(q,H,T\), the estimator is design-unbiased. Its exact variance is

\[
\operatorname{Var}(\widehat\theta)=\left(\frac{M}{N}\right)^2
\left(1-\frac{r}{M}\right)\frac{S_z^2(U)}{r},
\]

where \(S_z^2(U)\) uses denominator \(M-1\). The full residual variance is used only to evaluate retrospective design risk, not by an estimator accessing hidden labels. Uniform residual correction sets \(k=0\); uniform human averaging sets \(q=0\). The hybrid uses \(k=\min(\lfloor B/2\rfloor,B-2)\), preserving at least two randomized observations. New-pool targeting uses the fixed raw gap; original GenEval targeting prioritizes automatic rejection. We also evaluate a biased control that replaces only selected automatic scores with human labels, without extrapolating to unreviewed items.

Budgets are rounded **within source**: at nominal 10%, GenEval2 reviews seven of 64 images per source, or 14 total, rather than the pooled discovery budget of 13. Original GenEval reviews three of 24 per source, or 12 total. We evaluate 5%, 10%, and 20% budgets and replay each randomized design 10,000 times using common random priorities where appropriate. These are simulated accesses to existing labels, not new reviews. Point estimates remain unclipped so that numerical bounds are not confused with preservation of unbiasedness.

### 7.2 Targeting does not improve the primary mean estimate

**Table 5. Exact source-macro RMSE at nominal 10% review.** Units are score pp. Macro RMSE is the square root of the mean source MSE. Hybrid means raw-gap targeting for GenEval2 and rejection targeting for original GenEval. Local replacement is biased.

| Score version | Uncorrected | Uniform human | Uniform residual | Hybrid residual | Local replacement |
|:--|--:|--:|--:|--:|--:|
| Original GenEval official | 12.15 | 22.02 | 19.97 | 22.57 | 9.08 |
| GenEval2 earlier VQA | 20.98 | 12.86 | 12.14 | 14.50 | 14.02 |
| GenEval2 earlier GM | 11.21 | 12.86 | 7.60 | 9.84 | 9.02 |
| GenEval2 newer VQA | 10.96 | 12.86 | 11.08 | 12.13 | 3.69 |
| GenEval2 newer GM, primary | 2.81 | 12.86 | 6.41 | 8.48 | 2.39 |

The primary uniform-residual MSE is 0.00411161, versus 0.00718811 for the hybrid: an increase of **74.82%**. These are exact conditional design risks on the known finite pool, not population significance estimates. The newer GM already has small source biases: +0.648 pp for SDXL and +3.917 pp for Qwen-Image. Removing expectation bias introduces enough sampling variance to increase MSE above the uncorrected score's squared bias. For the earlier VQA score, which has larger bias, residual correction substantially reduces RMSE. Human correction is therefore neither inherently beneficial nor useless at a fixed small budget.

Why does the hybrid fail? Three targeted cases leave four randomized cases instead of seven. To beat uniform correction, the remaining residual variance would need to fall below approximately 59.95% of the full-pool variance. It instead becomes 104.72% and 104.85% for the two sources. The selected cases are useful for discovering holistic-judge false positives but do not sufficiently remove the GM residual variation governing mean estimation.

The original score ordering is correct for all source pairs in these particular references. For newer GM, uniform-residual replays retain the two-source order in 99.81% of draws, versus 98.61% for the hybrid. This is an evaluation of a known fixed ordering, not evidence that future generator rankings are repaired. Favorable local replacement errors likewise do not confer unbiasedness or coverage guarantees.

### 7.3 Narrow approximate intervals can undercover

We compare approximate t intervals using the randomized residual sample variance and finite-population correction with a conservative range-based construction. For \(H_i\in\{0,1\}\), a label-free residual range width on \(U\) is

\[
w_U=1+\max_{i\in U}q_i-\min_{i\in U}q_i.
\]

A two-sided 95% Hoeffding radius for the corrected mean is \((M/N)w_U\sqrt{\log(40)/(2r)}\) [10]. Both interval types are intersected with the logical interval implied by observed labels, \([\sum_{reviewed}H_i/N,(\sum_{reviewed}H_i+N-B)/N]\). Empty intersections count as coverage failures, not successful zero-width intervals.

At seven reviews per source, approximate t coverage for primary uniform correction is 91.53% on SDXL and 88.45% on Qwen-Image; hybrid coverage is 81.46% and 79.98%. Its narrower intervals cannot be read as nominally valid 95% inference. Conservative intervals cover in all replays, but average width is 89.06 pp, the remaining logical uncertainty. In the original GenEval hybrid, with only two randomized labels, t coverage ranges from 16.65% to 29.59%. Design-unbiased point estimation does not validate a small-sample interval based on sparse residual variation.

![Figure 3. Score correction and uncertainty. Exact design RMSE is distinct from replay interval coverage. At the primary budget, targeting increases GM estimation risk, while narrow approximate intervals undercover and conservative intervals remain broad. Coverage uses 10,000 replays; primary budget is seven reviews per source.](figures/manuscript_geneval2_audit_2026-11-08_correction.svg){#fig-correction}

## 8. How much human review is enough?

### 8.1 Separate retrospective planning from prospective guarantees

We specify RMSE targets of two and five pp and 95% marginal interval half-width targets of two and five pp. Three calculations answer different questions. First, **oracle RMSE planning** uses the current complete reference to compute exact residual variance for each budget; it is a retrospective design diagnostic. Second, **label-free sufficient RMSE planning** replaces unknown residual variance with the range bound \(S_z^2(U)\le [M/(M-1)]w_U^2/4\). Third, a **sufficient interval-width budget** uses the smaller of the Hoeffding radius and logical half-diameter \((N-B)/(2N)\).

The logical interval contains the fixed human mean for every possible unseen-label completion. Consequently, \(B\ge\lceil N(1-2\epsilon)\rceil\) is sufficient to obtain half-diameter at most \(\epsilon\). It is not a necessary lower bound for all inference procedures or an error guarantee around the original unbiased point estimate. Marginal per-source coverage is also not a simultaneous multi-source 95% guarantee.

### 8.2 Precision targets change the apparent value of targeting

**Table 6. Primary newer-GM oracle RMSE budgets, out of 64 per source.** Budgets use the already known human reference; they are not deployment certificates.

| RMSE target | Source | Uniform human | Uniform residual | Raw-gap hybrid |
|:--|:--|--:|--:|--:|
| 5 pp | SDXL | 11 | 7 | 11 |
| 5 pp | Qwen-Image | 38 | 15 | 24 |
| 2 pp | SDXL | 35 | 26 | 22 |
| 2 pp | Qwen-Image | 58 | 42 | 37 |

Uniform-residual oracle totals are 22 reviews for five pp and 68 for two pp, versus 35 and 59 for the hybrid. Targeting can therefore help at a different precision and budget, even though it fails the earlier fixed 10% primary comparison. We retain both findings rather than select the favorable target after observing outcomes. Neither result promises equivalent efficiency on an unseen pool.

Without human-dependent variance, the evaluated uniform-residual range bound requires 56 reviews per source for five-pp RMSE and 63 for two-pp RMSE. The selected interval construction reaches five-pp half-width at 58 per source, or 116/128 total, and two pp at 62 per source, or 124/128. These conservative sufficient budgets are much larger than oracle planning budgets; they do not prove that better intervals, estimators, or auxiliary information cannot save labels.

The uncorrected primary source biases happen to be below five pp on this reference, but that fact is known only after reviewing the pool. It is not a zero-label certificate. Similarly, the original GenEval Qwen subset has no human rejections, making an oracle variance calculation unusually favorable; a few sampled successes cannot prospectively establish that every unseen image passes.

![Figure 4. Budget and precision on the fixed pools. Exact retrospective risk curves and label-free sufficient constructions answer different planning questions. Bounds shown here are conservative guarantees for specified procedures, not universal minimum sample requirements. Each source contains 64 images.](figures/manuscript_geneval2_audit_2026-11-08_budgets.svg){#fig-budgets}

## 9. Discussion

### 9.1 What the reproduction establishes

The study reproduces the mechanics of GenEval2 evaluation and a conditional soft-aggregation alignment benefit on an independent selected image pool. It also reproduces the need to inspect the judge rather than assume its validity: the original GenEval subset underestimates its reference, and even high-AUROC GenEval2 scores coexist with primitive and holistic disagreements. However, the observed cross-generator contrasts do not reproduce a stable temporal worsening pattern. Our study therefore supports continued auditing as an evaluation requirement without claiming that every local mismatch is temporal drift.

The public methods and the authors' full empirical claims are different reproduction targets. Executable scoring, independent generated images, complete single-reviewer coverage, and matched-judge comparisons are substantive progress. They are not substitutes for the authors' original images, broader generator panel, independent human annotations, or longitudinal evidence. The paper's conclusions are deliberately scaled to the achieved reproduction level.

### 9.2 The connection to human-on-demand research

The historical research asks how to allocate human attention when judges share errors. GenEval2 provides a concrete measurement system in which that question can be revisited after a favorable alignment reproduction. In the same pool, raw holistic-atomic discrepancy finds some disagreements missed by inter-judge disagreement. This is a meaningful connection between the research programs: an improved benchmark judge can still need maintenance, and atomic evidence can guide inspections within that maintenance process.

The connection does not validate the original calibrated L everywhere. External transport reverses its favorable point ordering; rank transformation changes the GenEval2 discovery lists; a simple directional control explains much of the raw-gap enrichment; and the fixed hybrid fails to improve the primary mean-estimation risk. The accumulated evidence narrows the original hypothesis from a universal discrepancy advantage to a conditional audit signal whose usefulness depends on target, representation, reference, and acquisition cost.

### 9.3 A practical maintenance protocol

For benchmark maintenance, an audit should begin by naming its estimand: generation failure, binary judge disagreement, human mean, or a generator ranking. It should then freeze the reference protocol, judge configuration, and acquisition budget. A targeted stream can support case discovery, while a probability-sampled stream with recorded inclusion probabilities supports estimation. Separating the two purposes makes selection bias and residual variance visible.

Precision must be stated before claiming that a small review fraction is enough. “Ten percent reviewed” is not a guarantee of a two-pp accurate score or a narrow 95% interval. Prospective planning should compare feasible precision, human cost, and the consequences of approximate versus conservative inference. A new independent pool and an independently elicited reference would be necessary to validate a stronger deployment claim; repeatedly reviewing these same images would not supply that evidence.

### 9.4 What remains conditional

The earlier project proposed external recalibration, complete additional-judge atomic evaluation, and a unified rule-by-GPU-budget ablation. The present work completes external transport diagnostics, an additional holistic-judge comparison and small atomic panel, and separate selector and measured-cost analyses. It does not complete those three broader interventions. They remain possible follow-ups, not missing results to be silently marked finished.

Their necessity depends on the next claim. External recalibration requires a truly isolated development split and unseen confirmation. Complete additional-judge L evaluation would test whether a particular channel improves acquisition after accounting for cost. A full cost grid would test deployment efficiency under a specified acquisition system. None is required to report the current partial reproduction and negative audit results accurately; none can be claimed to have already solved drift.

## 10. Limitations and reproducibility

**Reference validity and dependence.** A single reviewer cannot establish consensus, and linked whole/atomic elicitation can induce dependence. The all-conditions construct includes official count semantics that may differ from ordinary prompt interpretation. The legacy continuous references and new binary references are not pooled. Confidence intervals conditional on those references do not capture their full epistemic uncertainty.

**Sampling and statistical power.** The core contains only 64 prompts, with two SDXL positives; challenge cohorts are smaller and near ceiling. Several AUROC intervals are undefined for some bootstrap samples. Generator labels, compositionality, visual quality, and native judge settings vary together. Cross-sectional source contrasts cannot identify a causal temporal drift trajectory. Exploratory intervals are not multiplicity-adjusted, and post hoc controls are labeled as such.

**Selection and development exposure.** Later GenEval2 audit, mechanism, correction, and budget studies reuse revealed labels. Feature/reference separation prevents accidental label use in execution but does not erase prior exposure. The original historical formal study has near-duplicate cross-split contamination. External development prompts reuse a fixed calibration without an independent completed confirmation study. None of these results should be presented as a fresh prospective test.

**Cost and scope.** Cached acquisition excludes some from-zero costs, whereas the external pilot measures them separately. Measured runtimes are deployment-specific and do not establish universal compute ratios. Full additional-judge atomic evaluation and the complete budget cross-product remain unexecuted. No optimal mixture weight, globally optimal sampling strategy, or best possible confidence interval is established.

**Verification and availability.** Analysis scripts, dated protocols, public aggregate JSON, and figures are retained in the project. Image hashes, model revisions, source hashes, and private review exports provide local provenance. Independent numerical implementations check the reported analyses; their agreement verifies calculations, not reference truth or external validity. Appendix C maps the principal tables to frozen evidence and scripts. This manuscript does not claim an already published public repository. Private human labels, selected review identities, raw logits, and model weights are not included in the public aggregate package.

**Human participation and reporting.** New review activity involved one person; simulations did not create additional participants. We report uncertain responses where they occur and do not manufacture a second annotator. No claim of institutional ethics approval, compensation protocol, or participant consent process is made without a documented basis. External datasets remain subject to their original access and licensing conditions.

## 11. Conclusion

An independent GenEval2 reproduction provides conditional evidence for soft atomic aggregation, but does not establish full numerical replication or immunity to benchmark drift. Connecting the reproduction to a prior human-audit program reveals three separations with practical consequences: strong ranking alignment does not eliminate judge-reference disagreements; useful disagreement discovery does not guarantee precise benchmark-mean correction; and low retrospective risk does not supply a label-free deployment guarantee.

Atomic information remains a plausible source of audit evidence, with local successes and clear failure boundaries. In the primary finite-budget correction experiment, its fixed targeted allocation increases rather than reduces mean-squared error. The supported outcome is therefore a partial reproduction and an empirically constrained maintenance framework: define the target, preserve independent reference evidence where possible, retain randomized coverage, account for acquisition cost, and state the precision that the available review budget can actually support.

## References

1. Dhruba Ghosh, Hanna Hajishirzi, and Ludwig Schmidt. 2023. *GenEval: An Object-Focused Framework for Evaluating Text-to-Image Alignment.* [arXiv:2310.11513](https://arxiv.org/abs/2310.11513).

2. Amita Kamath, Kai-Wei Chang, Ranjay Krishna, Luke Zettlemoyer, Yushi Hu, and Marjan Ghazvininejad. 2025. *GenEval 2: Addressing Benchmark Drift in Text-to-Image Evaluation.* [arXiv:2512.16853v1](https://arxiv.org/abs/2512.16853v1). Version-specific source used in this study.

3. Yushi Hu, Benlin Liu, Jungo Kasai, Yizhong Wang, Mari Ostendorf, Ranjay Krishna, and Noah A. Smith. 2023. *TIFA: Accurate and Interpretable Text-to-Image Faithfulness Evaluation with Question Answering.* ICCV. [arXiv:2303.11897](https://arxiv.org/abs/2303.11897).

4. Jaemin Cho, Yushi Hu, Roopal Garg, Peter Anderson, Ranjay Krishna, Jason Baldridge, Mohit Bansal, Jordi Pont-Tuset, and Su Wang. 2024. *Davidsonian Scene Graph: Improving Reliability in Fine-grained Evaluation for Text-to-Image Generation.* [arXiv:2310.18235](https://arxiv.org/abs/2310.18235).

5. Zhiqiu Lin, Deepak Pathak, Baiqi Li, Jiayao Li, Xide Xia, Graham Neubig, Pengchuan Zhang, and Deva Ramanan. 2024. *Evaluating Text-to-Visual Generation with Image-to-Text Generation.* [arXiv:2404.01291](https://arxiv.org/abs/2404.01291).

6. Baiqi Li, Zhiqiu Lin, Deepak Pathak, Jiayao Li, Yixin Fei, Kewen Wu, Tiffany Ling, Xide Xia, Pengchuan Zhang, Graham Neubig, and Deva Ramanan. 2024. *GenAI-Bench: Evaluating and Improving Compositional Text-to-Visual Generation.* [arXiv:2406.13743](https://arxiv.org/abs/2406.13743).

7. Shuhao Han, Haotian Fan, Jiachen Fu, Liang Li, Tao Li, Junhui Cui, Yunqiu Wang, Yang Tai, Jingwei Sun, Chunle Guo, and Chongyi Li. 2024. *EvalMuse-40K: A Reliable and Fine-Grained Benchmark with Comprehensive Human Annotations for Text-to-Image Generation Model Evaluation.* [arXiv:2412.18150](https://arxiv.org/abs/2412.18150). Citation follows the verified preprint title and author list.

8. Jannik Kossen, Sebastian Farquhar, Yarin Gal, and Tom Rainforth. 2021. *Active Testing: Sample-Efficient Model Evaluation.* ICML, PMLR 139:5753-5763. [Proceedings](https://proceedings.mlr.press/v139/kossen21a.html).

9. Anastasios N. Angelopoulos, Stephen Bates, Clara Fannjiang, Michael I. Jordan, and Tijana Zrnic. 2023. *Prediction-Powered Inference.* [arXiv:2301.09633](https://arxiv.org/abs/2301.09633).

10. Remi Bardenet and Odalric-Ambrym Maillard. 2015. *Concentration inequalities for sampling without replacement.* Bernoulli 21(3):1361-1385. [doi:10.3150/14-BEJ605](https://doi.org/10.3150/14-BEJ605); [arXiv:1309.4029v2](https://arxiv.org/abs/1309.4029v2).

11. Meta Platforms. *GenEval2 official implementation and benchmark documentation.* [Pinned repository](https://github.com/facebookresearch/GenEval2/tree/a6e82d2289e8d418f27f0adee77908b07060eea3), especially `evaluation.py`, `soft_tifa_analysis.py`, and `README.md`. Inspected through 8 November 2026.

## Appendix A. Additional numerical and protocol details

### A.1 Matched-judge source results and implementation sensitivity

**Table A1. Earlier-judge source AUROCs.** Newer-judge values appear in Table 3. Source names refer to generators, not judge identity.

| Source | VQAScore | Hard TIFA | Soft AM | Soft GM |
|:--|--:|--:|--:|--:|
| SDXL | 0.741935 | 0.931452 | 0.943548 | 0.951613 |
| Qwen-Image | 0.867965 | 0.887987 | 0.936147 | 0.988095 |

The earlier judge's primitive confusion counts are TP 538, TN 305, FP 50, and FN 47; the newer judge's are 549, 306, 49, and 36. All count the same 940 questions. Candidate-token sensitivity preserves all 24 evaluated AUROC point values, but does not imply identical probabilities. In the mechanism audit, maximum GM changes are approximately 0.000086 and 0.005054; the principal gap-selection lists remain unchanged. Eight original primitive soft values exceed one only by less than \(9\times10^{-9}\), consistent with the recorded floating-point tolerance rather than substantive probability mass. They are retained rather than silently clipped.

Both judges run with Torch 2.8, CUDA 13, and Transformers 4.57 in the matched comparison. The earlier model uses five weight shards totaling approximately 16.58 GB, stored on the cluster. Original GenEval uses a compatible Torch 2.0.1/CUDA 11.8/MMCV 1.7.2/MMDetection 2.28.2 environment rather than the historical Torch 1.12 runtime. Dependency compatibility and numerical replay are documented separately from exact environment reproduction.

### A.2 Discovery budgets and source allocation

**Table A2. Captured disagreements at 5% / 10% / 20% pooled budgets.** Core budgets are 7/13/26; the bulk-fill-excluded budgets are 6/12/23. Low-GM discovery is zero at all three core budgets.

| Pool and target | D | Raw gap | Midrank gap |
|:--|:--|:--|:--|
| Core, earlier | 6 / 7 / 10 | 6 / 11 / 18 | 2 / 5 / 9 |
| Core, newer | 1 / 3 / 6 | 7 / 12 / 15 | 1 / 2 / 6 |
| Excluded, earlier | 6 / 7 / 9 | 5 / 11 / 17 | 2 / 4 / 4 |
| Excluded, newer | 0 / 3 / 5 | 6 / 12 / 15 | 1 / 2 / 4 |

At the core main budget, raw-gap selection assigns three SDXL and ten Qwen-Image slots for the earlier target, capturing two and nine disagreements; the newer target allocation is two and eleven, capturing two and ten. These tiny source-specific counts do not establish transport robustness. Uniform random capture has exact hypergeometric 95% prediction ranges [0,5] and [0,4] for the two targets. These are prediction ranges for randomized lists, not confidence intervals for expected performance.

### A.3 Cost and reference accounting in the legacy study

The original 400-image development pool has 37 atomic failures: 35 claim-repair failures and two cases without a valid question. The formal pool's 209 unavailable rows affect 149 of 2,000 prompt groups. Missing atom scores are not replaced with invented zero scores. In the cached analysis, 1,566 atomic acquisitions are used and 1,034 images use fallback behavior, including the 209 unavailable rows. Hot-prefix cost is not the complete from-zero cost.

The additional-judge run preserves the stored identifiers `Qwen/Qwen3.8-27B` and `google/gemma-4-26B-A4B-it`; they are run-provenance labels rather than evidence that greater nominal capacity causes better auditing. Their complete atomic channel was not evaluated on the formal pool. The 48-image panel uses 12 newly authored prompts, two seeds, and two recorded generator sources. Its five uncertain answers admit 32 binary completions; because both machine judges answer Yes on those cases, their error-rate difference is unchanged across these completions. This does not remove uncertainty from either judge's absolute error rate.

The GenAI external pilot rescales existing 1-5 references as \((mean-1)/4\). Its 38-slot main budget follows the frozen pilot rounding, rather than silently replacing it with the 39 slots produced by ceiling 10% of 384. Its atomic-to-extra-judge cost ratio excludes the shared 222.875-second base holistic component. The held-out generator composition also differs across legacy pools: 600 Dreamina images in the original formal pool versus 100 in the follow-up. Neither change is a controlled temporal intervention.

## Appendix B. Design-risk and interval derivations

Conditional on fixed target set \(T\), the randomized residual sample mean is unbiased for the remaining population residual mean. Hence the correction estimator's expectation equals \(\overline q+N^{-1}\sum_i(H_i-q_i)=\theta\). Standard simple-random-sampling variance yields the expression in Section 7.1. No independence assumption about the fixed human labels is needed for this design-based statement. Reference error and future distribution shift remain outside its scope.

For uniform residual correction, \(\operatorname{Var}(\widehat\theta)=S_z^2(1/B-1/N)\). Thus a retrospective RMSE target \(\epsilon\) gives an oracle budget

\[
B\ge \left\lceil\frac{S_z^2}{\epsilon^2+S_z^2/N}\right\rceil,
\]

subject to the experiment's minimum stochastic budget of two and exact census handling. For a hybrid, the target set and remaining variance change with B, so we enumerate all integer budgets rather than invert a fixed-variance expression. The study checks both first-crossing and stable-tail feasible budgets; they coincide for the evaluated profiles. A curve can change abruptly when its targeted set removes an influential residual. This is conditional behavior on the current labels, not a prospective guarantee.

Since \(H_i\in[0,1]\), residuals on U lie within \([-\max_U q,1-\min_U q]\). A finite-population range-to-variance bound gives \(S_z^2(U)\le [M/(M-1)]w_U^2/4\). Substituting this into the exact design variance yields the label-free sufficient RMSE bound. For the probability interval, the standard without-replacement Hoeffding inequality gives the radius in Section 7.3. Census uncertainty is exactly zero and is handled separately. These conservative constructions are chosen baselines; sharper concentration, adaptive mixing, or alternative estimators could improve them.

The correction study evaluates 228 dataset/source/version/budget/design cells, including 156 randomized cells. Each randomized cell has 10,000 replays. The planning study evaluates 52 method profiles over 2,796 integer-budget points and 104 target rows. Reusing those labels permits exact risk assessment; it does not increase the effective sample size for generalization. Replay precision and scientific replication are different sources of evidence.

## Appendix C. Evidence map and local reproduction

The following project-relative files are part of the accompanying local research record, not citations to an already public archive. Aggregate files exclude per-image labels and selected identities. Manuscript figures are redrawn from these frozen aggregates with larger labels for article-scale reading; historical figures and data remain unchanged.

| Manuscript evidence | Frozen aggregate in `research/artifacts/` |
|:--|:--|
| Original GenEval, Table 2 | `original_geneval_96_results_2026-11-08.json` |
| Core and challenge summaries | `evaluation_validity_panels_2026-11-07.json` |
| Matched judges, Figure 1 | `geneval2_same_image_judge_shift_2026-11-07.json` |
| Discovery, Tables 4 and A2 | `geneval2_budget_audit_2026-11-08.json` |
| Post hoc mechanism controls | `geneval2_gap_mechanism_2026-11-08.json` |
| Correction, Table 5 | `geneval_score_correction_2026-11-08.json` |
| Budget planning, Table 6 | `geneval_budget_feasibility_2026-11-08.json` |

The older shared-error program is documented in `core_evidence_2026-10-05.md` and `manuscript_review_2026-10-05.md`. Principal legacy aggregates are `evalmuse_test_2600_frozen_comparison_bootstrap.json`, `fixed_pipeline_followup_bootstrap.json`, `matched_resource_performance_2026-10-04.json`, `matched_component_increment_posthoc_2026-10-04.json`, and `genai_development_pilot_results_2026-10-05.json`. The dated source reports preserve chronology, rule variants, and negative results.

Core analysis entry points include `scripts/analyze_geneval2_budget_audit.py`, `scripts/diagnose_geneval2_gap_mechanism.py`, `scripts/analyze_geneval_score_correction.py`, and `scripts/analyze_geneval_budget_feasibility.py`, with corresponding targeted tests. Input manifests and private-reference paths remain in the associated project-local run directories; users must supply authorized private inputs rather than infer labels from public aggregates. Model inference and weight installation were performed on the cluster. This manuscript's production uses existing local document tools and no new model inference or human annotation.
