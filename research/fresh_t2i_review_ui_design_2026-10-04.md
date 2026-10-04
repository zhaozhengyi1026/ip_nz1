# Fresh panel review UI design

Subject: 48 generated images; audience: nontechnical reviewers; single job: compare what is visible with the requested content, without knowing model identities or machine answers.

Frontend-design skill informs the layout, not the experimental rubric. Reuse the existing review behavior where applicable, but do not overwrite the historical 64-image review or its saved answers.

## Design decisions before implementation

- Palette: paper white #FFFFFF, panel blue-grey #F3F6FA, ink #171C24, muted #536171, divider #D8E0E9. Selected answers use ink with white text as explicitly requested.
- Typography: local Georgia for restrained image-counter display; Microsoft YaHei/Arial for readable Chinese/English body; Consolas for anonymous image IDs. No downloaded fonts or external network resources.
- Layout: picture and literal English/Chinese prompt on the left; a separately scrolling checklist on the right. On narrow screens, stack image before questions. Put language toggle immediately to the right of Reset, with the same button styling.
- Signature: a checklist completion strip showing answered/total requirements for the current image. This reflects actual work, not machine quality or model ranking. No decorative hero, motion, model badge or implied score.

The initial idea of showing a total image score was rejected: it could steer reviewers toward a summary verdict instead of independent visible-condition answers. Completion is the only numeric feedback before export.

## Required behavior and verification gate

Use the frozen rubric unchanged. Provide bilingual prompts and understandable requirement explanations; an English-language shell must not falsely claim that untranslated Chinese requirements are English. Answer values and CSV column names remain English regardless of display language. Offer yes/no/uncertain; an unanswered question is not no.

Reviewer ID is entered once and reused. Store draft answers, current position and language with a dataset-specific key; handle blocked localStorage visibly and encourage downloading a backup. CSV import/restore must validate dataset and rubric identity before replacing answers. Export notes safely against spreadsheet formula execution. Provide previous/next and image jump for re-review; switching images scrolls the question pane to the top without deleting answers. Reset requires confirmation and only clears this dataset.

Keep private mapping and machine scores entirely outside the shared folder and HTML payload. Do not disclose model names, seeds, original generation filenames or machine-derived hints. Preserve original prompt strings and anonymous review order.

Before asking humans to start: check rendered desktop/mobile layout, keyboard use, selected black state, prompt translations, persistence after refresh, image navigation, edit/export/reimport round trip, and absent identity fields. File-allowlist validation alone does not verify these UI behaviors, nor does blinding prevent stylistic guesses about model identity.
