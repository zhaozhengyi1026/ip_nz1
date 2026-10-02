# Question-wording tooling clean-checkout audit

2026-10-02 16:40 UTC+8. GitHub clone at
`Temp/repro-wording-332c8b9`, verified HEAD
`332c8b9114e52406794f827a92a909feb7c5dde9`.

No private images, hidden labels, local calibration receipts or production output
were copied into this checkout. A checkout-local `Temp` directory was created;
TEMP/TMP and matplotlib cache pointed to the original workspace Temp on D:.

Command: `python -m unittest discover -s tests -q`.
Observed:180 tests,177passes,3 explicit private-input skips,0failures,5.031s.
This includes the new test-label-access and existing-output rejection tests.
The original local workspace had180passes with private inputs present.

Scope: public-code regression reproducibility only. This does not independently
reproduce private-label calibration, GPU inference, complete108-pair selections,
test effect estimates, semantic-equivalence review or final project results.
Production629825 was separately observed Running elapsed50:57 with test question
generation1000/1851; its complete output still requires later verification.

The first local clone attempt failed Git ownership checks. GitHub clone succeeded
without changing global safe-directory configuration. No source worktree or user
changes were reset, and no incomplete experiment was resubmitted.
