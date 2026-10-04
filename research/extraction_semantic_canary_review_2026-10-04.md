# Extraction canary: structural success is not semantic acceptance

Job639596 completed16/16 structurally valid attempts on the first eight sorted
development prompt groups. This is a deliberately bounded lexical-order sample,
not representative coverage or blinded human review. Direct assistant inspection
of the prompt, final claims, source spans and questions finds unresolved risks.

| Group | Observation | Consequence |
|---|---|---|
| 00011 | Both variants interpret the leading spaced digits as visible text. The prompt does not unambiguously request lettering. | Unsupported disambiguation can invent a visual requirement. |
| 00012 | source_order treats the trailing “4” as a visible number; category_pass omits it. Neither records the ambiguity explicitly. | A format-valid output can invent or omit a requirement. |
| 00019 | Both mark “from the year 1965” as visually verifiable, while group00072 marks “from2010” invalid. | Inconsistent treatment of provenance: appearance can suggest an era, not establish manufacture year. |
| 00027 | source_order grounds the full “3D character model” proposition in only “3 d”; category_pass separates more of the phrase. | Source-character coverage and semantic completeness need separate checks. |
| 00086 | Both ask whether the shaman is “great” as a visually verifiable property; grass/moss relation is bundled. | Subjective status and atomicity are not certified by schema checks. |

There are also sensible outputs: the tree's precise age and award-winning status
are marked nonvisual; the spaceship's presence/location/close-up framing and
the shaman/staff activity are preserved. Do not discard these successes or use
only them as an evaluation subset.

Decision: neither variant passes the semantic acceptance gate for large-scale
production yet. Retain all raw outputs. Develop a separate ambiguity/nonvisual
policy on development prompts, then rerun bounded extraction; do not fix these
rows in place or choose a variant using test scores. A simple regex cannot be a
general semantic repair: numerical terms may express counts, visible text,
art style or nonvisual provenance depending on context.

This assistant review identifies concrete failure modes; it is not independent
human agreement, a per-claim error-rate estimate, or proof that one variant is
globally better. Further review should blind variant identity and assess source
support, atomicity, ambiguity and pixel verifiability separately.
