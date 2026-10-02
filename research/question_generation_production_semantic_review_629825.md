# Production question-wording semantic spot check

2026-10-02. Agent review, not independent human adjudication. Performed after
effect computation, but sample selection and review did not read scores or labels.
No output was regenerated or selected based on this review.

## Selection and scope

Compare original and successful reworded test questions by prompt_group/claim_id.
Among3467 changed question strings, sort ascending SHA-256 of UTF-8
`prompt_group + '/' + claim_id` and inspect the first20. No random seed or score
ranking enters selection. This is a small diagnostic sample of changed questions,
not an estimate of the population's semantic failure rate. Failed group03244 is
separately documented in the results report, not included among successful changes.

Source artifacts: original `qwen3vl-atomic-claim-questions-test-final.json` and
production `Temp/question-generation-production-629825/test/reworded-questions.json`.
The complete source artifacts and source/hash validation remain the authoritative
records; this review is interpretive, not a replacement validator.

## Reviewed questions

| Prompt/claim | Observed change and assessment |
| --- | --- |
| 03857/c02 | “Is mail present?” → “Is there mail present?”: same existence proposition. |
| 01315/c02 | Fighter-jet existence, adds “in the image”: no apparent condition change. |
| 03907/c03 | Plane existence, adds “there”: same proposition. |
| 03782/c01 | Mathematician existence, adds “there”: same wording meaning; profession identification is an inherited pixel-verifiability concern. |
| 00091/c05 | “Is the image 8k?” → “Is the image 8k resolution?”: makes an ambiguous quality/style request more literally resolution-based; not guaranteed equivalent. Resized pixels do not establish native render resolution. |
| 03365/c01 | Blackboard existence, adds “in the image”: same proposition. |
| 00744/c01 | Artwork existence, adds “there”: no apparent new omission; dating to1900s is outside this particular claim, not supplied by the rewording. |
| 01301/c11 | Many light sources, “present” → “in the image”: preserves qualitative plurality, not a precise count. |
| 03902/c01 | Shoemaker existence, adds “there”: same meaning; identifying an occupation is an inherited concern. |
| 03468/c02 | Visible-text existence, adds “there”: preserves claim; the exact word “Serene” is not the subject of this existence claim. |
| 02528/c03 | “Is the minivan sleek?” → “Is the minivan described as sleek?”: potential metalinguistic shift from appearance to being described that way; visual wrapper alone does not prove equivalence. |
| 03594/c04 | “camera at eye level” → “camera positioned at eye level”: same intended viewpoint, though actual camera position is inferred from perspective. |
| 02761/c01 | Goldfish existence, “present” → “there”: same proposition; swimming is outside this existence claim. |
| 02507/c03 | Cyberpunk style, “in” → “rendered in”: no apparent condition change. |
| 02034/c02 | Three snails, adds “there”: preserves explicit quantity. |
| 00198/c05 | Many bones, adds “there”: preserves qualitative plurality; location relation remains outside this count claim. |
| 01835/c01 | Tree existence, adds “there”: wording preserved, but source “tree bark texture” does not necessarily require a whole tree; inherited extraction concern. |
| 01976/c02 | Bread existence, adds “there”: preserves intended object from bread emoji; no new condition. |
| 02459/c01 | Soldier existence, adds “there”: same proposition; role inference is inherited. |
| 03171/c01 | Tourist-guide existence, adds “there”: same proposition; role inference is inherited. |

## Interpretation

Most sampled changes are grammatical existence reformulations. Two deserve explicit
caution: resolution literalization and “described as” instead of an appearance
judgment. These are review concerns, not independently adjudicated failure labels.
Several unchanged claim interpretations remain weakly verifiable from pixels;
preserving extraction preserves these problems rather than resolving them.

Do not use the20-question sample to claim that all8129 successful questions are
equivalent, that the2 flagged changes imply a10% population failure rate, or that
the entire pipeline tests alternative decomposition. The earlier canary's top-view
style interpretation remains another concrete caution. Statistical agreement of
aggregate effects is not evidence that every question retains identical meaning.
