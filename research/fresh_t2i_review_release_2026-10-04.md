# Fresh 48-image review: preparation and verification

This is a new exploratory panel, not a replacement for the completed historical review. It has 48 images and 336 requirement answers. The two VLMs each completed 336 machine judgments; their answers and model identities remain outside the reviewer folder. No new human answers have been collected.

## Reviewer instructions

Open `Temp/fresh-t2i-blind-assets-20261004/review/index.html`. Keep the whole `review` folder together; share only that folder, never its parent or the private mapping. The page uses relative image paths and needs no server. Do not clear this project Temp folder until the review and its backups have been safely archived.

Enter a reviewer name once. Read the prompt, look at the image, and answer each requirement: Yes, No, or Uncertain. All Yes is valid when nothing is wrong. Notes are optional. Unanswered entries remain blank in CSV; they are not converted to No or Uncertain. Previous and image jump allow editing. Reset clears only this panel's answers after confirmation. Chinese/English display does not change the English CSV fields and answer values; free-text names and notes keep the reviewer's language.

Browser saving was tested with installed Edge, but browser policies can block it. Download a JSON backup periodically and download the English CSV when finished. Restore Backup loads the JSON backup, not the CSV; its dataset and rubric must match. CSV exports include the last recorded UTC answer time; older drafts without recorded times must remain missing, not reconstructed. Free-text CSV cells beginning with spreadsheet formula characters are prefixed with an apostrophe for safety.

At least two independent reviewers are preferable. If only one participates, results remain single-reviewer exploratory evidence, not inter-reviewer agreement or general prevalence. Never consult machine answers or another reviewer's answers before fixing your own export. Human annotation is not required to continue independent extraction and resource-control experiments.

## Verification actually performed

- Independent asset check: exact 48 anonymous image IDs, 12 prompts with four images each, literal prompts, image SHA-256 and shared-file allowlist. HTML payload fields/conditions compared with the fixed rubric; model names, private map and network references excluded.
- Real Edge browser checks via Playwright 1.63.0: image loading, black selected option, persistent reviewer ID, previous/next and automatic form scroll reset, changed answer retained on refresh, English display beside Reset, English CSV with all 336 rows, formula-safe notes, backup/reset/restore round trip, wrong-dataset rejection without mutation, keyboard answer selection, narrow-screen overflow check, blocked-storage warning and emergency backup.
- Only question-panel desktop/mobile screenshots were visually inspected. Experimental image contents were not visually inspected by the assistant. Screenshots and browser test drafts are isolated in `Temp/fresh-ui-browser-tests`; these are not human labels.
- English translations cover all 84 fixed checklist conditions without changing the Chinese frozen rubric or VLM inference protocol. Count coverage and source boundary tests do not independently certify translation quality.

UI choices follow the frontend-design skill: image-first layout, larger bold question text, smaller plain answers, no score display, and a completion count rather than a quality score. Styling has no experimental role.

The independent asset check deliberately does not set `annotation_ui_ready=true` by itself: browser behavior and review-protocol checks are separate evidence. Neither structural validation nor machine-format success proves semantic accuracy. No model ranking or selector superiority is claimed from these files.
