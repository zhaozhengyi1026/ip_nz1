# Fixed VLM scoring protocol for the fresh panel

This exploratory protocol is fixed before new VLM outputs or human answers.
Use the frozen48 images and84 per-prompt checklist items. Each VLM produces
336 image/item observations (84 items × two seeds × two generators).
Run pinned Qwen3.8 and Gemma4 separately, greedy8-token generation, BF16,
thinking disabled; Gemma uses its previously verified eager expert backend.

Exact question template:

```
Does the image satisfy this requirement? Answer only Yes or No.
Original prompt: {original_english_prompt}
Requirement: {frozen_chinese_criterion}
```

The mixed-language input follows the fixed bilingual human rubric. It is a
distinct scoring channel from historical English holistic or generated atomic
questions; do not pool scores or reuse their calibrators. Some checklist units
contain conjunctive conditions and are not certified atomic claims.

Record first-token probability for the unchanged Yes/No token variants,
normalized Yes probability and their total mass, raw generated answer,
input/output tokens, inference seconds and peak allocated memory. Keep every
observation, including low mass and malformed answers, without selecting an
exclusion threshold after seeing results. Generation/source image hashes and
rubric hashes are verified before model loading. No human labels are read.

No new calibrator is fit on these48 images. Probabilities are uncalibrated;
binary predictions for descriptive disagreement use normalized Yes >=0.5.
Machine outputs remain outside the shared blind-review directory. Human answers
must be fixed before joining machine evidence. Human uncertain/unreviewed
responses are not silently assigned zero or converted to certain answers.

After annotation, describe per-image and per-prompt error/disagreement for both
judges and all six categories. Paired uncertainty uses12 prompt groups rather
than336 independent observations. This small, purpose-designed panel does not
establish general benchmark prevalence, model ranking, calibrated probability
quality, or audit-selector superiority. Existing2600-image primary results and
their audited target remain unchanged.
