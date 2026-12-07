"""Package only the explicitly allowlisted static output and inspected review PDF."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/"site"
OUTPUT=ROOT/"output"
CHECKPOINTS=ROOT/"review/checkpoints"
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    manifest=json.loads((ROOT/"review/build-manifest.json").read_text(encoding="utf-8"))
    if manifest["contentDate"] != "2026-11-10":
        raise ValueError("This archive workflow requires the November 10 checkpoint build. The final submission is a PDF.")
    for report in ["static-validation.json","browser-validation.json","file-access-validation.json"]:
        result=json.loads((ROOT/"review"/report).read_text(encoding="utf-8"))
        if not result["passed"]: raise ValueError("A required local check has not passed: "+report)
    pdf=OUTPUT/"pdf/Joshua-Svenson-Checkpoint-2.pdf"
    review=json.loads((ROOT/"review/pdf-validation.json").read_text(encoding="utf-8"))
    if not review["allPagesVisuallyInspected"] or review["sha256"]!=sha(pdf): raise ValueError("PDF visual review does not match the current PDF.")
    allowed=set(manifest["pages"]+manifest["publicFiles"])
    actual={p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
    if allowed!=actual: raise ValueError("Export differs from the explicit build allowlist.")
    OUTPUT.mkdir(exist_ok=True)
    CHECKPOINTS.mkdir(parents=True,exist_ok=True)
    package=OUTPUT/"Joshua-Svenson-Checkpoint-2-review.zip"
    readme="""Joshua Svenson - EC EN 340 Checkpoint 2 review draft
Prepared November 9, 2026. Not submitted.

Read Joshua-Svenson-Checkpoint-2.pdf for the six-page review copy.
To browse the complete local portfolio, extract this ZIP and open portfolio/index.html.
Keep the portfolio folders together. No server or installation is needed to read it.

The collection includes four distinct artifacts, the confirmed Design Journey summary,
source-derived figures, and selected raw-source downloads.
The receiver plots show a labeled 0-5 ms window; downloads preserve the full captures.
The PCB view represents design geometry, not a completed physical board.

Outstanding: actual peer feedback and a resulting revision, final technical review,
the deferred BYU Aim connection, and access through the actual submission channel.
Deadline reported by Joshua: November 10, 2026, at 10 p.m.

No hosting, publication, or submission has been performed.
"""
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr("READ-ME.txt",readme)
        z.write(pdf,pdf.name)
        for relative in sorted(allowed):
            z.write(SITE/relative,"portfolio/"+relative)
    with zipfile.ZipFile(package) as z:
        bad=z.testzip()
        if bad: raise ValueError("ZIP integrity error: "+bad)
        expected={"READ-ME.txt",pdf.name}|{"portfolio/"+p for p in allowed}
        if set(z.namelist())!=expected: raise ValueError("Unexpected ZIP member.")
        if any("Resources/" in p or ".history" in p or ".." in Path(p).parts for p in z.namelist()): raise ValueError("Internal source included.")
    sequence=1
    while (CHECKPOINTS/f"checkpoint-2-2026-11-09-baseline-{sequence:02}.zip").exists(): sequence+=1
    snapshot=CHECKPOINTS/f"checkpoint-2-2026-11-09-baseline-{sequence:02}.zip"
    shutil.copyfile(package,snapshot)
    if sha(package)!=sha(snapshot): raise ValueError("Snapshot copy mismatch.")
    result={"draftDate":"2026-11-09","dateBasis":"Client-provided session date, not an earlier submission.",
        "package":package.relative_to(ROOT).as_posix(),"snapshot":snapshot.relative_to(ROOT).as_posix(),
        "sha256":sha(package),"bytes":package.stat().st_size,"files":len(allowed)+2,
        "pdfSha256":sha(pdf),"feedbackReceived":False,"aimConnectionIncluded":False,"submitted":False,
        "checks":["Explicit site allowlist","ZIP CRC integrity","Exact member list","Snapshot hash matches review package"]}
    (ROOT/"review/snapshot.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
