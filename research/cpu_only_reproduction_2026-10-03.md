# Isolated CPU-only public reproduction

At2026-10-03 19:18, used a new Python3.12.3 venv under D:/HKUST/ip_nz1/Temp/analysis-cpu-venv-20261003 (not system-site-packages) to run GitHub checkout535ad6e at Temp/followup-clean-clone-20261003. No private images/labels were copied into that checkout and no model weights were downloaded. TEMP/TMP, pip downloads and MPLCONFIGDIR were directed to repository D:Temp locations.

The initial inherited BFSU package mirror failed SSL/TLS. Explicit official PyPI installation succeeded, with certificate verification intact. `requirements-analysis.txt` pins the five primary and eleven resolved transitive versions from this actual successful installation, not speculative latest dependencies. Pip24.0 is the venv installer; this record is Windows/Python3.12 evidence, not a Linux/platform-independent binary guarantee.

Actual checks:

- 268tests:265 passed/3 private-input skips (13.646s).
- `verify_fixed_pipeline_followup_sample.py`: full independent grouping and membership reconstruction passed,362eligible components/363groups/4643images,2500seen+100heldout.
- `verify_published_figure_rebuilds.py --output-dir Temp/cpu-only-figure-rebuild-20261003`: all four PNGs byte-identical. Fresh aggregate receipt remains in that checkout's ignored Temp. SVG current deterministic hash5dbeaf1b29152e41cf25fd90d72d55501f8c6bcf17f54177023439059d052cd8, with the existing historical-SVG caveat unchanged.

Explicit module availability checks confirm no torch/transformers installed and
an isolated venv prefix; `pip check` reports no broken requirements.

The interpreter was invoked by absolute venv path, rather than relying on an activated shell. README contains the corresponding Windows setup. Public testing, sampling and plotting do not require PyTorch/Transformers. Private inference replay still requires the separate frozen SuperPOD runtime, models, images and private receipts; none of these CPU checks reproduces model scores or establishes original prompt isolation, exact compute matching or semantic equivalence.
