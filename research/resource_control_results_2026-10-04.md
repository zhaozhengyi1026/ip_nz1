# Development64 incremental resource pilot

Job642556 completed0:0 in3:28 (Slurm step3:32). All frozen64 sample IDs and three phase grids passed independent checking after rsync recovery. Receipt, inputs and checker SHA are in `artifacts/resource_control_full_check_2026-10-04.json`. This study did not read human labels or fit new selectors/calibrators.

| Addition | Visual calls | Unavailable images | Load s | Total attempt s | Preprocess s | Inference/decode s | Input/output tokens | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Historical Qwen3-VL8B atomic | 244 | 6 | 11.053 | 28.214 | 7.783 | 20.403 | 218751/489 | 16.837 |
| Qwen3.8 holistic | 64 | 0 | 24.879 | 19.505 | 2.163 | 17.333 | 59142/128 | 51.884 |
| Gemma4 holistic | 64 | 0 | 27.508 | 37.703 | 2.059 | 35.636 | 19238/128 | 48.297 |

All372 actual calls succeeded with binary decoded answers. One Qwen3.8 call had first-token binary probability mass below .9; it remains in the report, not deleted or recoded as failure. The six frozen atomic-question failures are explicit unavailability, not six fake zero-cost visual attempts. Native processor resolutions are not standardized. Input-token counts across architectures are not interchangeable units of price or visual fidelity.

Measured hot attempt costs are .441/.305/.589 seconds per **cohort image** respectively; the atomic average includes six unavailable images. Its average per available image is .486 seconds. Loading plus attempts is39.267/44.384/65.211 seconds. These are scoped component sums, not complete billed job time: container startup, imports, logging and teardown also consume allocation. Loading costs depend on cache state and order; this is one run, not a replicated speed benchmark. No confidence interval for runtime is justified from this single allocation.

The observation rules out using equal visual calls as a compute-cost surrogate: many short calls from a smaller model can cost less than one call per image from a larger model. On these64 samples, Qwen3.8 has lower hot attempt cost than atomic while Gemma4 has higher cost; including loading changes the ordering of atomic versus Qwen3.8. Do not selectively choose one boundary after seeing this result.

## Missing cost-effectiveness evidence

This closes the development inference-timing pilot, **not plan5.3/E3**. Question generation is cached and unmeasured here; it cannot be assigned zero cost. Historical extraction semantics are imperfect and the new semantic policy failed its development review. Equal64-image coverage does not yield equal total acquisition budget, and no error Recall was evaluated in this pilot.

The next matched-resource experiment must freeze two explicit boundaries (incremental cached-question inference, and fresh acquisition including question generation), count unsuccessful acquisition, preserve unavailable-image fallback, use the unchanged evaluator-error target, and report Recall/Captured Error Mass at identical human budgets. It must also measure acquisition on its actual evaluation pool rather than presenting development64 extrapolations as observed test costs. Compare all extra-judge alternatives, disclose native processing differences, and retain the historical post-reveal/exploratory status. More model compatibility tests cannot substitute for this main research requirement.
