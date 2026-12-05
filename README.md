# Joshua Svenson’s engineering portfolio

The final EC EN 340 portfolio is [Joshua-Svenson-ECEN340-Final-Portfolio.pdf](output/pdf/Joshua-Svenson-ECEN340-Final-Portfolio.pdf). The [local collection](site/ecen340/index.html) and [print view](site/review.html) use the same artifact records.

The course deadline is December 10, 2026 at 10:00 p.m. MST. The course upload location still needs confirmation. The PDF is prepared for Joshua’s review and upload.

## Rebuild

Run these from the portfolio folder. Set `$portfolioPython` to the bundled Codex Python executable with NumPy, Pillow, ReportLab, and pypdf. The evidence script defaults to KiCad 9’s ngspice DLL and `../MCP6001.lib`. To use another location, set `PORTFOLIO_KICAD` or `PORTFOLIO_MCP6001_MODEL` before running it.

~~~powershell
& $portfolioPython -B scripts/prepare-final-evidence.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/export-review.ps1
& $portfolioPython -B scripts/validate.py
& $portfolioPython -B scripts/validate-submission.py
~~~

Use `scripts/inspect-browser.ps1` for the responsive browser checks and `scripts/inspect-browser.ps1 -FileAccess` to test local file access. Render and inspect all eight PDF pages after layout or figure changes. Check the exported page count and contents destinations in the PDF validation report.

Content lives in `content/`. The source-derived figures are generated in `assets/evidence/portfolio/`. The analysis script writes the numerical record and raw-export hashes to `review/final-measurements.json`. The final [evidence and verification notes](review/final-submission-review.md) explain the setup limits and source decisions.

The November 10 PDF and archived revision records remain available under `output/pdf/` and `review/checkpoints/`.
