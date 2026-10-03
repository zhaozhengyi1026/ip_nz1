# Follow-up question generation: completed, before image scoring

## Later clarification — 2026-10-03 21:51

The report below preserves the pre-scoring observation date. All image scoring
and follow-up analysis have since completed; its closing dependency note is
historical, not a current instruction to download or launch another job.

An independent PowerShell recount of `questions-final.json` and join to the
frozen follow-up manifest reproduces331 successful schema records,32 failed
groups,1468 claims,1436 visually-verifiable claims and1436 questions. Success
does not imply nonempty questions: groups01711/01852/01613/00973 each have zero
questions and together affect28 images. Combined with230 generation-failure
images (218 seen/12 held-out), total atomic unavailability is258, matching the
frozen calibration application. No sample, question or score was changed.
Source SHA-256 remains
`2e252c5ef3a6b3b8195ad517bc84c0d1e69ec3d95879eb71d96b5d4be20f566a`.
This recount verifies structure and membership counts, not semantic correctness.

Observed and locally verified 2026-10-02, approximately22:50 China time. This report contains no follow-up human-label results.

Job632265 completed with Slurm `COMPLETED 0:0`, elapsed01:20:33 (srun step01:20:40). The original fixed Qwen revision and schema9 source-grounded claims/questions pipeline processed all363 prompt groups. Base331 successes/32 failures; the unique original-policy retry processed precisely the32 failures and recovered0. Final331 successes/32 unavailable groups. No second retry, prompt changes, or sample deletion.

Final structure:1468 claims,1436 visually-verifiable claims,1436 questions; all valid claims have exactly one question. Mean meaningful-character source coverage0.9706173211868236, minimum0.5. All32 remaining failures are claim_repair structural validation failures, not missing job outputs. On the frozen2600-image manifest these failures affect230 images:218/2500 seen and12/100 held-out. The230 images remain in the study and follow the original proportional atomic-failure stratum policy; do not assign fabricated atomic scores.

Local verification independently revalidated full membership, prompts, claim/question structure and coverage; reconstructed exactly one complete retry merge; compared final-validation with recomputation; checked production runtime's source-freeze hash and original production source bytes. Recovered final/retry/report hashes equal independently observed remote hashes:

| Artifact | SHA-256 |
| --- | --- |
| questions-final.json | 2e252c5ef3a6b3b8195ad517bc84c0d1e69ec3d95879eb71d96b5d4be20f566a |
| final-validation.json | 79aa7e0f5e3d579c6e36afaaa07de68489b346bba124368e634fe4d4ecb9dd5e |
| retry-questions.json | 9b510d663b36362c206cee250efed17bc29d2985179970b9f04b493ad5642b9c |

Remote artifacts: `/scratch/mscbdtspod2026/zzhaodn/ip_nz1/artifacts/followup-question-production-632265/`; local recovered evidence: repository `Temp/followup-question-production-632265/`.

## Semantic limitations: agent-only diagnostic inspection

Read the three successful groups with lowest meaningful-character coverage, ordered by coverage then prompt ID. This is a deliberately adverse diagnostic sample, not representative sampling, independent human review, or a population error-rate estimate.

- 01535, coverage0.5: "place your text here flowers decoration" generated decoration/flowers questions but no question about placing text. The phrase is ambiguous; structural success does not establish complete coverage.
- 01222, coverage0.5263: conversational/nonvisual wording plus digital-art style generated a person-presence question that is not clearly entailed by the prompt, and a subjective beauty question. Source-character coverage alone does not prove grounded, objective visual judgments.
- 02526, coverage0.6622: airplane/plush-toy presence and comparative size are represented, but the "Front" phrase is not tested. Ambiguous grammar remains a limitation.

These findings are disclosed without changing frozen templates, coverage thresholds, membership, retry policy or subsequent scoring. Character overlap and schema compliance are operational gates, not semantic quality certification. Preserve these limitations when interpreting atomic/discrepancy results.

Next dependency: finish image download/uploads and full remote CRC/SHA/decode validation before visual GPU inference. Final questions are no longer a blocking dependency; labels remain unopened by follow-up tools.
