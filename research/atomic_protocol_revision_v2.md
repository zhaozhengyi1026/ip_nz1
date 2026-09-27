# Atomic prompt protocol revision v2

Revised before opening any replacement-development or test labels, using only prompt text and generated claim artifacts from the two 20-prompt canaries.

## Why v1 was revised

The v1 instruction required a separate object-presence claim for every noun mentioned inside a relation or activity. That is not a minimal atomic decomposition. A question such as “Is the train in a swamp?” already tests the train, the swamp, and their spatial relation. Adding “Is a train present?” and “Is a swamp present?” double- or triple-weights the same source requirement when atomic probabilities are averaged.

The second, disjoint canary made this systematic: many otherwise faithful records were marked incomplete only because a relation endpoint lacked redundant presence. This strictness improved neither source coverage nor identifiability of the relation and would bias scores toward noun count.

## v2 semantic unit

One atomic unit is one minimal independently falsifiable proposition explicitly supported by a contiguous prompt span.

- A standalone or coordinated depicted subject receives a bare presence proposition.
- An explicit attribute, count, style, relation, or activity receives its own proposition.
- A complete relation/activity proposition may include its subject and object; its endpoints do not receive extra presence propositions solely because they occur in that relation/activity.
- If an endpoint is independently listed or modified elsewhere, its corresponding presence/attribute proposition is retained.
- Compound colors, materials, counts, styles, and predicates are split when they are independently falsifiable.
- Quoted visible text keeps separate generic text-presence and exact-content propositions.
- Non-pixel-verifiable requirements are retained as invalid claims and never receive image questions.
- Exact duplicate normalized claims are deterministically removed and logged. This does not change semantics.
- Safe output type aliases are normalized to the nearest allowed scoring type and logged; `viewpoint` maps to `style`.

## Gates before expansion

1. Structural success and every failure retained with raw generation.
2. Prompt-only audit on a disjoint canary, reporting both prompt exactness and individual proposition defects.
3. No use of images or human scores to revise extraction semantics.
4. A protocol/version/hash freeze before any replacement labels are opened.

The earlier v1 artifacts remain valid evidence of development history, but v2 supersedes the endpoint-presence rule for future generation and audit.
