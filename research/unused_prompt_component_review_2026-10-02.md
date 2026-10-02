# Metadata-unused prompt component review

Agent-only, label-free inspection on2026-10-02. No independent human adjudication,
model calls or new split. Actual full-universe lexical graph has38edges at
cosine≥0.9 or symbol-preserving whitespace/case equivalence. Candidate components
touching any known-used group are conservatively excluded. This leaves379groups
in378components, one fewer group than the earlier direct-neighbor inventory.
The candidate-only pair02937/02938 belongs to one component, not two independent
prompt units. Components are lexical, not a verified semantic taxonomy.

All14 retained nearest-used pairs with similarity≥0.8 were read in full, without
scores, labels or images:

| Candidate / used | Difference | Interpretation |
|---|---|---|
|03224 /03238|Blackboard quote vs period|Different required symbols; shared text-rendering template, not exact equivalence|
|03917 /03916|Statistician: wide vs medium shot|Same base scene, framing variant|
|03879 /03881|Sailor: medium vs wide shot|Same base scene, framing variant|
|03637 /03636|Carpenter: long shot vs close-up|Same base scene, framing variant|
|00735 /00734|Airport: Maya vs Gothic revival; lighting|Shared detailed scene template, substantive style change|
|03641 /03640|Cartoonist: long vs Dutch-angle shot|Same base scene, camera variant|
|01487 /01569|Parity violation vs quantum field|Different abstract subject, shared microscope/rendering template; pixel verifiability uncertain|
|02123 /01982|Tent relation/size vs furniture/ring counts|Different spatial/count requirements; furniture phrase dominates similarity|
|03220 /03262|Blackboard # vs registered-mark|Different required symbols; shared template|
|03242 /03262|Blackboard > vs registered-mark|Different required symbols; shared template|
|02881 /02880|Oiler: medium vs long shot|Same base scene, framing variant|
|00845 /00846|Illustration: fly vs self love|Different subject, common style phrase; semantic ambiguity|
|03768 /03766|Lawyer: overhead vs aerial shot|Same base scene; possibly overlapping top-view framing|
|00395 /00496|Cat–cow vs hamster–cat hybrid|Different animal combination; shared compositional template|

## Implication before any new experiment

These pairs falsify the convenient assumption that retained cosine<0.9 implies
semantic novelty. Some are clearly related scene variants despite different
group IDs; other high-similarity pairs require materially different content.
This is why neither punctuation deletion nor treating every high-similarity
pair as exact equivalence is appropriate.

A future conservative protocol could exclude all queued template neighbors
regardless of the agent's interpretation, before effects are known. That would
remain a chosen grouping rule, not proof that lower-similarity paraphrases are
absent. No such new test was selected or scored here. Original results remain
unchanged, and its prospective isolation gap remains unresolved.

Sources: `artifacts/unused_prompt_component_audit.json` and its source-hashed
inventory. Both diagnostics fit the same full2991-group corpus (ordering differs
only), so group connectivity—not a new fitted similarity threshold—is the added
screen. No performance-based thresholds were chosen.
