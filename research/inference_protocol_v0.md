# Inference protocol v0 (pre-pilot freeze candidate)

Status: design candidate; must be validated on SuperPOD before freezing.
Updated: 2026-09-25.

## 1. Roles and model candidates

| Role | Candidate | Reason | Important caveat |
| --- | --- | --- | --- |
| Holistic judge A | Qwen/Qwen3-VL-8B-Instruct | Open weights; official GenEval 2 implementation uses the Qwen3-VL family for VQAScore and Soft-TIFA | Must pin revision and verify exact Yes/No token probability extraction |
| Holistic judge B | google/gemma-3-12b-it | Different model family and vision stack; 12B remains within the proposed 7B–14B range | Gated by acceptance of Google's Hugging Face terms; throughput and tokenization require measurement |
| Atomic judge | Qwen/Qwen3-VL-8B-Instruct | Directly follows the released GenEval 2 Soft-TIFA pattern and avoids adding a third large checkpoint | Shares a backend with holistic judge A, so atomic and holistic errors are not independent |
| Question generator | Qwen/Qwen3-VL-8B-Instruct in text-only mode, or its text backbone if supported | No extra paid API; questions can be generated once per unique prompt and cached | Must generate questions without seeing the image or any human annotation |

### Training-data overlap risk

EvalMuse was publicly released in December 2024. Qwen3-VL-8B was released in
October 2025, and Gemma 3 was released in 2025, so temporal ordering does not
exclude training-data or benchmark contamination. The official materials checked
so far do not provide dataset-level membership lists sufficient to establish
whether EvalMuse images, prompts, or annotations were excluded:

- Gemma 3 describes broad web, code, mathematics, and image sources, but does not
  enumerate image datasets at the level needed for an EvalMuse exclusion claim.
- The Qwen3-VL repository and technical materials checked do not establish an
  EvalMuse-specific exclusion.

Therefore the study must disclose overlap as unknown, not claim clean zero-shot
evaluation. A small robustness run with `Qwen/Qwen2-VL-7B-Instruct` is preferred
if resources permit: Qwen2-VL was released in August 2024, before EvalMuse's
public release, which reduces direct benchmark-publication contamination risk but
does not prove that the underlying images or prompts were absent from pretraining.
Model release date is only a temporal control, not a decontamination guarantee.

InternVL3/3.5 is not the preferred second holistic family because its language
component is initialized from or built with Qwen-family components. It can remain
a robustness alternative, but “different checkpoint” must not be described as
fully independent model families.

## 2. Frozen inputs and prohibited inputs

Every automatic inference row may read only:

- `sample_id`, `prompt_group`, `prompt`, `generator`, `img_path`;
- the image bytes referenced by `img_path`;
- cached prompt-derived atomic questions;
- frozen model checkpoints, processors, prompts and decoding parameters.

Automatic inference and selection must not read:

- `human_score_raw_1_5` or `human_score_01`;
- human element scores or human-selected failure labels;
- any test-set aggregate derived from human labels;
- model-selection decisions made after revealing test errors.

## 3. Holistic score

Use the same semantic question for both judges:

> Does this image faithfully satisfy the factual content and requested
> attributes in the prompt below? Ignore purely aesthetic preference unless the
> prompt explicitly requests a style. Answer Yes or No. Prompt: {prompt}

For each judge, extract the next-token probability mass for validated variants
of `Yes` and `No`, then normalize:

`s = P(Yes variants) / (P(Yes variants) + P(No variants))`.

Do not use self-reported confidence or parse a generated numeric rating. Before
the pilot, inspect each tokenizer and confirm:

1. which leading-space/case variants are single tokens;
2. whether the chat template puts the answer at the expected next-token position;
3. whether summed Yes/No probability mass is non-negligible;
4. whether batching returns the same scores as single-example inference within
   a documented floating-point tolerance.

If a model cannot produce stable Yes/No probabilities, replace it before the
pilot or mark a generated-logit scoring protocol explicitly; do not silently mix
probability scores and ordinal scores.

The development-set calibration functions `h1` and `h2` map raw scores to the
human `[0,1]` scale. The audited score is frozen as:

`q = (h1(s1_raw) + h2(s2_raw)) / 2`.

Initial calibration candidates are isotonic regression and logistic calibration.
Choose one using only development data and record its out-of-fold behavior.

## 4. Atomic questions and score

Generate questions from the prompt only. The generator receives no image and no
human label. Cache one JSON record per `prompt_group` and reuse it for every
generator output corresponding to that prompt.

Required JSON structure:

```json
{
  "prompt_group": "00110",
  "prompt": "A puffin sitting in a booth ...",
  "questions": [
    {"id": "a01", "question": "Is there a puffin?", "answer": "Yes", "type": "object"},
    {"id": "a02", "question": "Is the puffin sitting in a booth?", "answer": "Yes", "type": "relation"}
  ]
}
```

Generation constraints:

- cover explicit objects, counts, attributes, relations, activities and requested
  styles that are visually verifiable;
- avoid adding facts not present in the prompt;
- use one visually testable condition per question when possible;
- include the expected answer;
- cap the number of questions at a development-frozen value (initial candidate:
  12) and never select questions after viewing the image;
- invalid JSON, empty lists and unanswerable questions are recorded as failures,
  not converted to negative visual judgments.

For each valid question, the atomic judge uses the same normalized answer-token
probability principle as Soft-TIFA. Let the valid per-question scores be `a_j`.
The initial atomic summary is their arithmetic mean. Record minimum score,
question count, invalid-question count and inference failure count separately.

Fit `g(a_mean)` on development labels only to put the atomic mean on the same
scale as `q`. The candidate discrepancy is:

`c = |q - g(a_mean)|`.

Also retain the directional signal `max(q - g(a_mean), 0)` for development-only
analysis. It cannot replace the predeclared absolute discrepancy after test
labels are revealed.

## 5. Automatic feature schema

The selector-visible CSV contains exactly these conceptual fields:

| Field | Meaning |
| --- | --- |
| `sample_id` | Stable unique row identifier |
| `prompt_group` | Cluster/split identifier |
| `generator` | T2I generator identifier |
| `judge_1_score_raw`, `judge_2_score_raw` | Raw normalized Yes probabilities |
| `judge_1_score`, `judge_2_score` | Development-calibrated scores |
| `audited_score` | Mean calibrated holistic score `q` |
| `disagreement` | `|judge_1_score - judge_2_score|` |
| `atomic_mean_raw` | Mean valid atomic score |
| `atomic_score` | Development-fitted `g(atomic_mean_raw)` |
| `atomic_risk` | Development-frozen atomic-only risk, initially `1-atomic_score` |
| `discrepancy` | `|audited_score - atomic_score|` |
| `discrepancy_overestimate` | `max(audited_score-atomic_score, 0)` |
| `complexity` | Frozen complexity baseline, initially valid atomic question count |
| `atomic_question_count` | Valid cached question count |
| `atomic_invalid_count` | Invalid/unanswerable cached question count |
| `holistic_failure_*`, `atomic_failure` | Explicit failure indicators |
| cost fields | Runtime, visual calls/tokens and peak-memory accounting keys |

No field in this file may be calculated from test human ratings.

## 6. Failure handling

- A failed holistic call is retried once with the identical inputs and recorded.
- Persistent failures do not receive a fabricated score. The sample remains in a
  failure report and is excluded only by a rule frozen before label reveal.
- Atomic parser failures are `unknown`, not score zero.
- If all atomic questions fail, discrepancy is missing and discrepancy-based
  methods must follow a predeclared fallback (candidate: lowest selection
  priority plus a separate failure baseline).
- Report failure rates by generator and prompt complexity to detect selective
  missingness.

## 7. Pilot acceptance checks

Before running all 400 pilot images:

1. Run 10 images end-to-end on both holistic models and the atomic backend.
2. Confirm image loading, deterministic outputs, score range, and cache identity.
3. Measure cold-load time, warm per-image time, batch-size limit, peak GPU memory,
   token counts and failure rate.
4. Manually inspect prompts/questions for 20 prompt groups selected without human
   scores.
5. Only then run the 400-image development pilot and reveal its hidden labels.

## 8. Items that require SuperPOD information

- available GPU model(s), GPU memory and number of GPUs per job;
- scheduler/interactive access method;
- permitted shared storage path and quota (EvalMuse images require roughly
  55 GB compressed plus extracted working space);
- outbound Hugging Face access or an approved model/data transfer route;
- Hugging Face token availability and acceptance of the gated Gemma terms;
- maximum job wall time and whether containers/conda environments are supported.
