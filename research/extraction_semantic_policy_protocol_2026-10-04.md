# Development-only extraction policy experiment

Fixed after inspecting failures from the original eight-group canary and before new policy generations. This is iterative development, not independent confirmation or a preregistration of the historical experiments.

Two variants: unchanged source-order control from the original template freeze; the same template plus semantic policy v1. Both use the same pinned Qwen3.8 revision, schema, literal prompt, claim cap, greedy generation, token limits and four-stage extraction/repair/question pipeline. Existing source files and outputs from historical production extraction are not modified. The bounded canary runner gains a separate freeze argument; old eight-group behavior remains the default.

Select the first 16 sorted unique prompt groups from the fixed replacement development 400-image manifest. The first eight were inspected to author the policy; the next eight were not. Report these subsets separately, and report all 32 attempts, including malformed outputs or extraction failures. The new eight are development generalization checks, not the untouched formal test set. No images, human scores or test labels are read by this run.

Policy: retain ambiguous digits and wording explicitly as invalid rather than inventing their interpretation; retain manufacture date, exact age, awards and rank as nonvisual; preserve genuine visible text, counts, physical relations/actions, and the existing visual-style convention. Source spans must support complete propositions; split independent conditions without silently deleting source requirements. The policy uses invalid_reason prefixes within the unchanged schema, not a regex rewrite or new claim type.

Success requires more than valid JSON. Review every output for unsupported visual-text conversion, nonvisual provenance, ambiguous interpretation, full proposition source support, modifier/relationship coverage and atomicity. Track valid/invalid claim counts so marking everything invalid cannot masquerade as success. Record surviving counterexamples on both subsets. Direct assistant review is not independent human semantic certification; there is no universal per-claim correctness ground truth here.

Do not advance either template to full production merely because schema checks pass or invalid counts rise. Do not select using formal test error recall. Do not edit individual result rows. Measured runtime includes failed generations and repair stages. A subsequent policy revision must use a new artifact and retain this trial's failures.
