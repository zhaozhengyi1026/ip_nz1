# Replacement 400-image pilot resource estimate

This estimate uses the successful job `614938` and earlier image-scoring smoke measurements. It is a capacity estimate, not a result claim.

## Observed smoke workload

- 7 unique prompts, 32 valid questions, mean 4.57 questions/prompt, range 3–7.
- Main prompt inference (initial claims + repair + questions): 67.95 seconds total, or 9.71 seconds/prompt, excluding model load and the explicit repeat check.
- End-to-end job wall time with model load, container overhead, and repeat check: 153 seconds.
- Peak Qwen3-VL memory: 17,750,743,552 bytes (about 16.53 GiB).
- Atomic image-question inference: about 0.0975 seconds/call in job `614683`.

## Projection for 400 unique prompts/images

- Prompt calls: 400 initial claim calls, at least 400 repair calls, 400 question calls, plus feedback repairs when validation fails.
- Point estimate: about 1,829 valid image-question calls (`400 × 32/7`); smoke-range bound 1,200–2,800.
- Prompt-generation raw inference point estimate: about 3,883 seconds (64.7 minutes). Allow 1.5–2.5 H800-hours for longer prompts, feedback repairs, serialization, and failures.
- Atomic image scoring raw inference: roughly 2–5 minutes at the smoke rate; allow 15–30 minutes wall time including image loading, model load, validation, and artifact writing.
- Two holistic judges: raw warm inference is about 36 seconds for Qwen3-VL and 108 seconds for Gemma 3 over 400 images; conservatively allow 10–20 minutes each including model and container overhead.
- Selective image transfer: smoke observed 18.50 MB transferred for 10 images, projecting about 0.74 GB for 400 images; decoded files project to about 0.56 GB. Actual values depend on selected PNG compression.
- Question artifact storage projects to only a few megabytes; model caches already exist on SuperPOD.

Recommended reservation: run stages as separate one-GPU batch jobs, budget roughly 3 H800-hours total for the first replacement pilot, and retain per-stage artifacts so failed prompts can be retried without recomputing successful records.
