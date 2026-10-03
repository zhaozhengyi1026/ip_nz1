# Whole-pool uniform-random supplement results

Post-reveal exploratory supplement, not replacement of the original conditional
missingness-stratified random baseline and not repair of historical protocol
compliance. Saved selections preceded this supplement's label evaluation but
historical labels/results were already known.

Each study used100 seeds6910–7009, three pools and budgets5/10/20%, totaling900
selections. Whole-pool IDs were uniformly sampled with no atomic-missingness
quota. Both900-cell selection freezes independently reproduced before labels;
each study's5400 seed endpoint/count values and108 aggregate mean/SD values
passed cross-checks. Five endpoints were checked using the historical evaluator;
counts use the frozen automatic-feature `atomic_failure` flag.

## Ten-percent budget,100-seed averages

| Study/pool | Error recall | Precision | Error mass captured | Common-error recall |
| --- | ---: | ---: | ---: | ---: |
| Original/all | 9.7883% | 30.2308% | 9.9223% | 9.8375% |
| Original/seen | 9.7491% | 27.5900% | 9.8646% | 9.8333% |
| Original/held-out | 9.7511% | 38.5167% | 9.9177% | 9.8098% |
| Follow-up/all | 9.9281% | 29.2115% | 9.9920% | 10.0763% |
| Follow-up/seen | 9.8695% | 28.7400% | 9.9757% | 9.8049% |
| Follow-up/held-out | 9.7297% | 36.0000% | 9.9674% | 8.9474% |

All-pool recall between-seed standard deviations are0.9464 percentage points
(original) and0.9242 points (follow-up). These are variability of randomized
selection on the fixed pool, **not population confidence intervals**.
Expected uniform recall and captured mass analytically equal B/N; a finite
100-seed average need not equal that expectation exactly. No favorable seeds
were selected. Selected atomic-failure counts average20.43 original and25.78
follow-up, unlike the historical control's fixed missingness quota.

The original and follow-up historical all-pool10% combined recalls were13.20%
and13.33%, respectively. This supplement does not establish combined superiority
over discrepancy: that question retains the original paired endpoint contrasts.
Do not substitute these random averages in previously frozen plots or call the
randomization SD a significance test for a selector.

All nine cells per study, including5/20% budgets, are preserved in
[original aggregates](artifacts/uniform_random_original_aggregate_2026-10-03.json)
and [follow-up aggregates](artifacts/uniform_random_followup_aggregate_2026-10-03.json).
Private seed metrics remain under Temp. An initial unpublished calculation used
a broader common-error definition; corrected v2 uses both judges individually
wrong by>.25, same error direction, agreement difference≤.10. Old output is
retained for traceability and is not the source for this report.
