# Joshua Svenson's engineering portfolio

The final course deliverable is [Joshua-Svenson-ECEN340-Final-Portfolio.pdf](output/pdf/Joshua-Svenson-ECEN340-Final-Portfolio.pdf). The website tells the same project story and includes the PDF and selected source evidence. The course deadline is December 10, 2026 at 10:00 p.m. MST; the upload location still needs confirmation. Joshua's review of the revised personal wording and attribution is pending.

## Clean publishing build

A clean Linux checkout needs Python 3.9 or newer and Git. No packages, SPICE installation, or browser are needed for the build. From the repository root:

```sh
git clone <repository-url> portfolio
cd portfolio
python3 -B scripts/build-site.py
python3 -B scripts/validate.py
python3 -B scripts/validate-http.py
python3 -m http.server 8000 --directory site
```

Open http://localhost:8000/. Netlify uses the same build and validation commands and publishes `site/`. The builder empties that generated directory, creates the seven HTML views from committed content and measurements, and copies only the images, plots, evidence downloads, styles, and finished PDF named in its generated allowlist. The static validator checks all references and anchors and compares the exported files to that list. The course archives and internal reports are not publishing inputs.

For browser checks, install Node 22 or later and Chrome or Edge, then run `node scripts/browser-check.mjs`. It starts a local HTTP server and exercises the pages at 1440, 390, and 320 px, checking overflow, images, contrast and keyboard interaction. The browser script currently locates Windows Chrome or Edge; configure an executable path on other platforms. Review screenshots in `tmp/final-browser-screenshots/` and manually inspect figure labels, captions, and the PDF.

## Local authoring and PDF export

The checked figures and measurements are committed. To regenerate them locally, use Python with NumPy and the evidence script's ngspice and MCP6001 model dependencies. On the original Windows setup, set `$portfolioPython` to the Python executable with NumPy, Pillow, ReportLab and pypdf, then run:

```powershell
& $portfolioPython -B scripts/prepare-final-evidence.py
python -B scripts/build-site.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/export-review.ps1
& $portfolioPython -B scripts/validate-submission.py
```

The evidence script defaults to KiCad 9's ngspice DLL and `../MCP6001.lib`; set `PORTFOLIO_KICAD` or `PORTFOLIO_MCP6001_MODEL` for other locations. Browser PDF export is a local authoring step, not part of publishing. Inspect all exported pages after layout or figure changes. The analysis record and source decisions are documented in [final evidence and verification notes](review/final-submission-review.md).
