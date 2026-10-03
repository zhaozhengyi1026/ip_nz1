# Offline manuscript preview

Observed2026-10-03 22:01 with locally installed Pandoc3.10.1. This is a reading
preview, not a venue-formatted submission or a completed visual-layout audit.

Run from the repository root, keeping outputs on D under `Temp`:

```powershell
$env:TEMP='D:\HKUST\ip_nz1\Temp'
$env:TMP=$env:TEMP
pandoc research/manuscript_v0.md --from=markdown+tex_math_single_backslash --to=html5 --standalone --mathml --embed-resources --resource-path=research --metadata pagetitle='When T2I Judges Agree and Are Wrong' --output=Temp/manuscript-preview-20261003.html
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
