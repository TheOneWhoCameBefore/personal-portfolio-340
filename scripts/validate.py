"""Validate the generated static portfolio without third-party dependencies."""
from __future__ import annotations
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.refs, self.images, self.headings = [], [], [], []
        self.main = self.lang = self.title = False
        self.scripts = []
        self.inline_script = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs: self.ids.append(attrs["id"])
        if tag == "html": self.lang = attrs.get("lang") == "en"
        if tag == "title": self.title = True
        if tag == "main": self.main = True
        if tag == "h1": self.headings.append("h1")
        if tag in ("a", "link") and attrs.get("href"): self.refs.append(attrs["href"])
        if tag in ("img", "script") and attrs.get("src"): self.refs.append(attrs["src"])
        if tag == "img": self.images.append(attrs)
        if tag == "script": self.scripts.append(attrs.get("src", "<inline>"))

def main():
    errors, warnings = [], []
    pages = sorted(SITE.rglob("*.html"))
    manifest = json.loads((ROOT / "review/build-manifest.json").read_text(encoding="utf-8"))
    exported_pages = {path.relative_to(SITE).as_posix() for path in pages}
    expected_pages = set(manifest["pages"])
    if exported_pages != expected_pages:
        errors.append(f"HTML inventory differs from the manifest: {sorted(exported_pages ^ expected_pages)}")
    reviewed = json.loads((ROOT / "review/final-pdf-validation.json").read_text(encoding="utf-8"))
    allowed_external = {
        "https://policy.byu.edu/view/aims-of-a-byu-education",
        "https://aims.byu.edu/",
        *manifest["contactLinks"],
    }
    if not reviewed["passed"]:
        errors.append("The reviewed course PDF validation record must pass.")
    documents = {}
    for path in pages:
        doc = Document()
        text = path.read_text(encoding="utf-8")
        doc.feed(text)
        rel = path.relative_to(SITE).as_posix()
        documents[path.resolve()] = doc
        for ok, message in [(doc.lang, "English language declared"), (doc.title, "page title present"), (doc.main, "main landmark present"), (len(doc.headings)==1, "exactly one H1"), (len(doc.ids)==len(set(doc.ids)), "unique IDs")]:
            if not ok: errors.append(f"{rel}: {message} failed.")
        for img in doc.images:
            if "alt" not in img: errors.append(f"{rel}: image lacks alt attribute.")
        if doc.scripts: errors.append(f"{rel}: unexpected script dependency {doc.scripts}.")
        for forbidden in ["{{", "/mnt/j/", "file:///", "J:\\Documents", "Resources/google drive export", ".history/.git", "Partner 1 Name", "Person &amp; Person"]:
            if forbidden in text: errors.append(f"{rel}: unexpected internal/draft token {forbidden!r}.")
    references = 0
    for path, doc in documents.items():
        for ref in doc.refs:
            references += 1
            parts = urlsplit(ref)
            if ref in allowed_external: continue
            if parts.scheme or parts.netloc:
                errors.append(f"{path.name}: unexpected external runtime/link dependency {ref}")
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            if not target.is_relative_to(SITE.resolve()):
                errors.append(f"{path.name}: reference escapes exported site: {ref}")
                continue
            if target.is_dir() and parts.path.endswith("/"):
                target = (target / "index.html").resolve()
            if not target.is_file():
                errors.append(f"{path.relative_to(SITE)}: missing local target {ref}")
                continue
            if parts.fragment and target.suffix == ".html":
                target_doc = documents.get(target)
                if target_doc is None or unquote(parts.fragment) not in target_doc.ids:
                    errors.append(f"{path.name}: missing anchor {ref}")
    allowed = set(manifest["publicFiles"]) | set(manifest["pages"])
    exported = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
    for missing in sorted(allowed - exported):
        errors.append(f"Missing exported file from build allowlist: {missing}")
    for unexpected in sorted(exported - allowed):
        errors.append(f"Unexpected exported file outside build allowlist: {unexpected}")
    for relative in manifest["publicFiles"]:
        path = SITE/relative
        if path.suffix == ".svg":
            try: ET.parse(path)
            except Exception as exc: errors.append(f"Invalid SVG {relative}: {exc}")
        if path.exists() and path.read_bytes() != (ROOT/relative).read_bytes():
            errors.append(f"Asset copy changed unexpectedly: {relative}")
    downloadable_pdf = SITE / reviewed["pdf"]
    if not downloadable_pdf.is_file() or hashlib.sha256(downloadable_pdf.read_bytes()).hexdigest() != reviewed["sha256"]:
        errors.append("The downloadable PDF differs from the reviewed PDF.")
    artifacts = json.loads((ROOT/"content/artifacts.json").read_text(encoding="utf-8"))
    if len({a["id"] for a in artifacts}) != 4: errors.append("Four unique artifact IDs required.")
    for a in artifacts:
        if a["course"] != "EC EN 340": errors.append(f"Course mismatch {a['id']}")
        for field in ("problem", "contribution", "result", "demonstrates"):
            if not a[field].strip(): errors.append(f"{a['id']}: missing {field}.")
    course_path = SITE / "ecen340/index.html"
    course = course_path.read_text(encoding="utf-8") if course_path.is_file() else ""
    for required in ("Design Journey", "BYU Aims", "Intellectually Enlarging", "Character Building", "Revision", "AI: Codex", 'id="ai-disclosure"'):
        if required not in course: errors.append(f"Course page missing required honest status {required!r}")
    report = {
        "contentDate": manifest["contentDate"],
        "passed": not errors,
        "pagesChecked": len(pages),
        "localReferencesChecked": references,
        "exportedFiles": len(exported),
        "uniqueArtifacts": len(artifacts),
        "errors": errors, "warnings": warnings,
        "scope": "Static build, local files/anchors, basic semantics/alt presence, asset allowlist and selected private-path/unsupported-claim checks. Browser and human technical review are separate."
    }
    (ROOT/"review/final-static-validation.json").write_text(json.dumps(report, indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if not errors else 1)
if __name__ == "__main__": main()
