# Exploratory compute and atomic robustness protocol v1

Date: 2026-10-01. Status: design fixed in source; execution gates pending.

## Interpretation and scope

This supplements the completed frozen experiment. Its design follows inspection
of formal results and is therefore post-reveal exploratory. The original audited
score, labels, test pool, calibration, thresholds, and formal selectors remain
the reference experiment. This protocol cannot establish prereveal confirmation.

Use all 400 replacement-development rows and all 2,600 formal-test rows.
Reuse verified images and exact model revisions already used. Use development
labels only to calibrate new scores and choose any scalar mixing weight. Do not
choose subsets from test errors or the completed manual review.

## Extra holistic information

Repeating a deterministic identical question supplies no meaningful information
baseline. Instead, use this fixed alternative holistic question for both judges:

> Compare the image with the description below. Does the image satisfy the
> described objects, their counts, attributes, actions, and relationships?
> Include requested text and style when present. Evaluate the complete
> description rather than visual quality alone. Answer Yes or No.
> Description: {prompt}

Keep tokenizer, image preprocessing, Yes/No probability calculation, precision,
model revisions, and decoding identical to the original holistic runs. Record
the exact template and its hash in every output. Fit development-only monotone
calibration for each new score using the existing fitting implementation.

Compute four-score disagreement as the range of the two original and two
alternative calibrated holistic scores. Also report original-pair disagreement
and alternative-pair disagreement separately. The audited target remains the
mean of the original calibrated pair. Never replace the audited score with an
ensemble and attribute that target change to selection quality.

## Call-budget comparison

For each image with m frozen atomic questions, budget m additional visual calls.
The alternative holistic route needs two calls per image. Where m < 2, retain
the original disagreement signal for BOTH compared routes; record the fraction
affected. Where m >= 2, compare four-score disagreement against original
holistic--atomic discrepancy. The holistic route uses at most the atomic
route's additional visual-call budget; do not spend redundant calls to inflate
its measured cost. Report the full-pool original discrepancy separately because
this availability rule changes the exploratory selector.

Use identical missing-question handling and stable sample-ID tie breaking.
Freeze new selection IDs before opening evaluation labels in the new analysis.
The labels have previously been revealed; this ordering provides an audit trail,
not fresh blinding. Evaluate 5%, 10%, and 20% budgets in all/seen/heldout pools;
the focus is recall and captured error mass at 10%, delta=0.25, tau=0.10.
Report paired prompt-cluster bootstrap differences with 2,000 replicates and
seed 6910. Report actual time, calls, tokens, peak memory, and failure rates.
Call-budget matching does not imply matching GPU seconds or tokens. No GPU-time
superiority claim is supported unless the measured budgets support it.

Prompt-only atomic generation cost is shown both as the measured lower bound
and as an amortized cached cost; failed-generation timing remains unavailable.
Development compute and test compute must be reported separately.

## Atomic backend robustness

Answer the original frozen questions with Gemma 3 at its existing exact revision.
Use the original atomic scoring semantics and the same question validity gate.
Do not regenerate questions. Fit its atomic calibration on development only.
Compare acquisition ranks and recall/mass against the existing Qwen backend,
with the same budgets, pools, tie breaking, missingness, and bootstrap setup.
This tests backend sensitivity conditional on the frozen question set. It does
not test decomposition quality or universal template robustness.

As a CPU-only calibration sensitivity, report identity mapping and the frozen
development monotone mapping for each backend. Treat identity as a scale
sensitivity, not a substitute for calibrated scoring. No test-label tuning.

## Execution gates and resources

1. Implement explicit template selection and output template hashes in the
   holistic runner; verify the legacy default is preserved.
2. Verify the atomic runner supports Gemma's tokenizer/model and probability
   semantics before creating production jobs. Run a label-independent ten-row
   canary with decoded-answer and next-token checks on both pools.
3. Check image paths, checkpoint caches, quota, and available partitions through
   approved read-only SSH checks. If SSH fails, request VPN restoration.
4. Refresh `savail` before submitting. Run long work through Slurm under account
   `mscbdtspod2026`, one GPU per job, without running inference on login nodes.
5. Estimate wall time from the actual canary. Historical test measurements are
   ~219 s Qwen holistic, ~702 s Gemma holistic, and ~878 s Qwen atomic for 2,600
   rows; these exclude loading, retries, scheduler delays, and Gemma atomic
   throughput. They cannot determine a reliable new total duration.
6. Save a machine-readable freeze receipt with protocol/implementation hashes,
   manifests, model revisions, templates, and selector rules before production
   output inspection. On canary failure, log the change and increment protocol
   version before starting production.

## Required deliverables

- Canary validation and run receipts; per-route output integrity validation.
- Development calibration receipts and exploratory selection freeze.
- Aggregate comparisons, bootstrap intervals, cost-effectiveness figure, and
  backend/calibration sensitivity table with explicit post-reveal captions.
- Task-log entries, manuscript limitations/results update, and completion audit
  stating which original cost/robustness requirements the evidence addresses.
