# Offline manuscript preview

## Heading fix validated — 22:15

Regenerated the HTML and PDF with the revised print CSS. The new PDF remains
21 pages with four images; extracted full-document text is identical to the
previous PDF after whitespace normalization. No final text block on any page
exactly matches a source heading. Pages1/2/15/16/17/18 were actually inspected:
the three formerly isolated headings now start with following text on the
next page. This check does not detect every possible typography issue.

Current reading PDF SHA-256:
`8e89bce24b83ffb78239116d5a272e7a722f01b3d90c551c9b0a86f76c070ca2`.
Previous PDF preserved as `Temp/manuscript-reading-before-heading-fix.pdf`.
Comparison and screenshots: `Temp/pdf-heading-fix-review-20261003/`.

## Remaining-page review — 22:13

All21 pages of the first PDF were rendered locally. In addition to the five
previously inspected pages, pages1/2/3/5/6/7/8/11/12/15/16/17/18/19/20/21
were actually viewed. No obvious cropped text or figure was observed, but
Introduction, exclusion sensitivity and Limitations headings appeared alone at
page ends. The print CSS now applies `break-after: avoid` to headings. The
existing PDF/hash below predates that CSS revision and requires regeneration;
the revised pagination has not yet been verified. This visual review is not
sentence-by-sentence numerical verification or a publication layout standard.

## PDF reading version — 2026-10-03 22:11

Chrome CDP `Page.printToPDF` generated `Temp/manuscript-reading-20261003.pdf`
from the fully loaded wider HTML: A4 portrait,0.6-inch margins, backgrounds
enabled, no venue template or submission. The21-page PDF contains all four
embedded images. A PyMuPDF audit found no text blocks extending beyond page
boundaries and extracted the displayed primary values0.1544/0.1320 and follow-up
13.33/13.46. An initial diagnostic incorrectly searched for0.1333 rather than
the manuscript's percent display13.33; that false mismatch was corrected in
the audit, not by changing manuscript results.

Actual PDF raster inspection included pages4/9/10/13/14, covering formulas,
the generator chart, primary table/budget chart and resource figure. No obvious
clipping was observed in these pages; this is not all-page pagination or
numerical certification. Evidence: `Temp/manuscript-pdf-review-20261003-checked/`.
PDF SHA-256:
`7f3defca4d87b7c38ab291d811d1d356b02d72cbce6e0a1be8838d9be6ccedfe`.
The PDF remains ignored and must be regenerated after manuscript changes.

Observed2026-10-03 22:01 with locally installed Pandoc3.10.1. This is a reading
preview, not a venue-formatted submission or a completed visual-layout audit.

Run from the repository root, keeping outputs on D under `Temp`:

```powershell
$env:TEMP='D:\HKUST\ip_nz1\Temp'
$env:TMP=$env:TEMP
pandoc research/manuscript_v0.md --from=markdown+tex_math_single_backslash --to=html5 --standalone --mathml --embed-resources --resource-path=research --css=research/manuscript_preview.css --metadata pagetitle='When T2I Judges Agree and Are Wrong' --output=Temp/manuscript-preview-20261003.html
```

The explicit `tex_math_single_backslash` extension is required for the source's
LaTeX delimiters. An initial default-Markdown conversion produced zero MathML
elements; the corrected conversion produced31. The corrected HTML contains four
embedded image data URLs, zero external image references, zero external script
references and one result table. No new packages or remote services were used.
HTML structural checks do not prove browser layout, equation interpretation,
every numerical claim or independent experimental reproduction.

The generated file remains ignored under Temp. Regenerate after source changes;
do not treat an older preview as automatically synchronized with the manuscript.

At22:03, an actual Edge top-page screenshot exposed a duplicate title caused
by using `title` metadata alongside the source heading. The command now uses
`pagetitle`, leaving one visible document heading. Section-fragment screenshots
from Edge and Chrome were blank, including with a virtual-time delay; this is
not evidence of correctly rendered equations. Further browser diagnostics are
required before declaring the formula-page layout verified. Browser profiles
and screenshots remain beneath project Temp.

## Browser-state and visual inspection — 22:06

A local Chrome CDP session opened the file without a fragment, waited for
`document.readyState=complete`, fonts and all image decodes, then scrolled to
specific headings before capture. Actual state: one h1,31 MathML elements,
four decoded images, body width676px in a1400px viewport, document height24519px.
Five nonblank screenshots (top, problem formulation, primary results, case
review and resource control) were captured and visually inspected. Equations,
table rows and captions are readable; no observed horizontal overflow in these
views. The narrow default body scales the three-panel resource figure down,
so improving preview width remains useful. No claim about all sections,
mobile rendering, print pagination or every figure label follows from these
five views. The prior blank CLI captures do not establish a content defect;
their exact cause was not isolated.

Local evidence: `Temp/manuscript-cdp-review-20261003/receipt.json` and five PNGs;
diagnostic script `Temp/check_manuscript_preview.mjs` uses Node22 built-in fetch
and WebSocket, no new package. The owned headless browser was closed afterward.
Preview SHA-256 at inspection:
`5087560704a560d3d04396d64d9f202802cc79adf8fb10f881b052004bd4c92d`.

## Wider reading layout — 22:08

`manuscript_preview.css` separates a60rem figure area from46rem prose and
table widths. Rebuilt HTML still contains one h1,31 MathML elements and four
decoded original images. CDP observes body width1024px in the1400px viewport.
Resource, formula and primary-result screenshots were actually inspected;
resource labels are larger, formulas readable, table columns separated.
An initial MathML overflow rule introduced unwanted scroll controls and was
removed; table padding and rules were added after inspecting the first wider
render. Evidence is under `Temp/manuscript-cdp-review-20261003-wide-final/`.
The earlier HTML hash above refers to the older default-width preview, not this
rebuilt version. Mobile and print rules are provided but have not been visually
validated. No manuscript content or published image bytes changed.
