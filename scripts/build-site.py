"""Build the public portfolio with Python 3.9+ and the standard library."""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))

def esc(value):
    return html.escape(str(value), quote=True)

def paragraph(value):
    return "<p>" + esc(value) + "</p>"

def figure(media, base):
    return '<figure class="evidence-figure"><img src="' + base + esc(media["src"]) + '" alt="' + esc(media["alt"]) + '"><figcaption>' + esc(media["caption"]) + ' <a href="' + base + esc(media["src"]) + '">Open full-size figure</a></figcaption></figure>'

profile = read("content/profile.json")
submission = read("content/final-submission.json")
reflection = read("content/reflections.json")
by_id = {a["id"]: a for a in read("content/artifacts.json")}
artifacts = [by_id[i] for i in submission["project"]["artifactOrder"]]
if len(artifacts) != 4 or len(set(by_id)) != 4 or any(not re.fullmatch(r"[a-z0-9-]+", a["id"]) for a in artifacts):
    raise ValueError("Expected four unique safe artifact IDs")
pdf = "output/pdf/" + submission["pdf"]
public = {"assets/styles.css", "assets/favicon.svg", "assets/submission.css", submission["cover"]["src"], pdf}
for a in artifacts:
    public.add(a["media"]["src"])
    public.update(m["src"] for m in a.get("secondaryMedia", []))
    public.update(e["path"] for e in a["evidence"])
for item in public:
    p = Path(item)
    if p.is_absolute() or ".." in p.parts or not (item.startswith("assets/") or item == pdf):
        raise ValueError("Unsafe public path: " + item)
    if not (ROOT / p).is_file():
        raise FileNotFoundError(item)
if SITE.is_symlink():
    raise ValueError("Refusing to replace a symlinked site directory")
if SITE.exists():
    shutil.rmtree(SITE)
SITE.mkdir()
for item in sorted(public):
    target = SITE / item
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / item, target)

layout = (ROOT / "templates/layout.html").read_text(encoding="utf-8")
def page(path, title, description, base, body, course=False):
    values = {"TITLE":esc(title), "DESCRIPTION":esc(description), "BASE":base,
              "COURSE_CURRENT":' aria-current="page"' if course else "", "BODY":body}
    text = layout
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    if re.search(r"\{\{[A-Z_]+\}\}", text):
        raise ValueError("Unresolved template token")
    target = SITE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")

def rows(base):
    result = []
    for a in artifacts:
        result.append('<a class="work-row" href="' + base + 'artifacts/' + esc(a["id"]) + '/index.html"><span class="work-number">' + f'{a["number"]:02}' + '</span><img class="work-thumb" src="' + base + esc(a["media"]["src"]) + '" alt="" loading="lazy"><div><h3>' + esc(a["title"]) + '</h3><p>' + esc(a["summary"]) + '</p><div class="meta">' + esc(a["milestone"]) + '</div></div><span class="row-arrow" aria-hidden="true">↗</span></a>')
    return "".join(result)

def pdf_link(base):
    return '<a class="button" href="' + base + esc(pdf) + '" download>Download final portfolio PDF</a>'

home = '<div class="container"><section class="hero"><div><p class="eyebrow">BYU / COMPUTER ENGINEERING STUDENT</p><h1>Joshua<br>Svenson.</h1><p class="intro-copy">' + esc(profile["introduction"]) + '</p><div class="actions"><a class="button" href="ecen340/index.html">Explore the laser tag project ↗</a>' + pdf_link("") + '</div></div><figure class="hero-figure"><img src="' + esc(submission["cover"]["src"]) + '" alt="' + esc(submission["cover"]["alt"]) + '"><figcaption>' + esc(submission["cover"]["caption"]) + '</figcaption></figure></section><section class="work-section" id="work"><div class="section-top"><div><p class="eyebrow">Selected engineering work</p><h2>' + esc(submission["project"]["title"]) + '</h2></div></div><p>' + esc(profile["about"]) + '</p><div class="work-list">' + rows("") + '</div></section></div><section class="about-section" id="about"><div class="container about-grid"><h2>About me</h2><div class="about-copy">' + paragraph(profile["introduction"]) + '</div></div></section>'
page("index.html", "Joshua Svenson | Computer Engineering", profile["introduction"], "", home)

aims = "".join("<h3>" + esc(a["name"]) + "</h3>" + paragraph(a["paragraph"]) for a in reflection["aims"])
reviews = "".join("<h3>" + esc(reflection[k]["heading"]) + "</h3>" + paragraph(reflection[k]["source"]) + paragraph(reflection[k]["paragraph"]) for k in ("revision", "authorReview"))
course = '<div class="container"><header class="page-head"><div class="breadcrumb"><a href="../index.html">Home</a> / EC EN 340</div><p class="eyebrow">Course collection / Fall 2026</p><h1>' + esc(submission["project"]["title"]) + '</h1><p class="intro-copy">' + esc(profile["about"]) + '</p>' + figure(submission["cover"], "../") + pdf_link("../") + '</header><nav class="course-nav" aria-label="Collection navigation"><a href="#artifacts">Four artifacts</a><a href="#design-journey">Design Journey</a><a href="#byu-aim">BYU Aims</a><a href="#revision">Revision</a><a href="../review.html">Print view</a></nav><section class="course-artifacts" id="artifacts"><h2>Selected work</h2><div class="work-list">' + rows("../") + '</div></section><section class="journey-section" id="design-journey"><h2>Design Journey</h2><div class="journey-copy">' + "".join(paragraph(p) for p in reflection["paragraphs"]) + '<h3>Next step</h3>' + paragraph(reflection["nextStep"]) + '</div></section><section class="journey-section" id="byu-aim"><h2>BYU Aims</h2><div class="journey-copy">' + aims + '<p><a href="' + esc(reflection["aimSource"]["url"]) + '">' + esc(reflection["aimSource"]["title"]) + '</a></p></div></section><section class="readiness-section" id="revision"><h2>Revision and review</h2>' + reviews + '<div class="disclosure"><strong>AI disclosure</strong>' + paragraph(reflection["ai"]["disclosure"]) + '</div></section></div>'
page("ecen340/index.html", "EC EN 340 | Joshua Svenson", "Laser tag receiver design and transmitter LED characterization.", "../", course, True)

for i, a in enumerate(artifacts):
    sections = "".join('<section class="artifact-section"><h2>' + title + '</h2>' + paragraph(a[key]) + '</section>' for title, key in (("The problem","problem"),("My contribution","contribution"),("Result","result")))
    figures = figure(a["media"], "../../") + "".join(figure(m, "../../") for m in a.get("secondaryMedia", []))
    approach = "".join("<li>" + esc(x) + "</li>" for x in a["approach"])
    limits = "".join("<li>" + esc(x) + "</li>" for x in a["limitations"])
    links = "".join('<li><a class="evidence-link" href="../../' + esc(e["path"]) + '">' + esc(e["label"]) + '</a><span class="small">' + esc(e["kind"]) + '</span></li>' for e in a["evidence"])
    next_link = ('<a href="../' + esc(artifacts[i+1]["id"]) + '/index.html">Next: ' + esc(artifacts[i+1]["title"]) + ' →</a>') if i+1 < len(artifacts) else '<a href="../../ecen340/index.html#design-journey">Read the Design Journey →</a>'
    body = '<div class="container"><header class="page-head"><div class="breadcrumb"><a href="../../index.html">Home</a> / <a href="../../ecen340/index.html">Project overview</a></div><p class="eyebrow">' + esc(a["milestone"]) + '</p><h1>' + esc(a["title"]) + '</h1><p class="intro-copy">' + esc(" ".join(profile["about"].split(". ")[:4]) + ".") + '</p></header><div class="artifact-layout"><article class="artifact-main" aria-label="Engineering explanation">' + sections + figures + '<section class="artifact-section"><h2>What I learned</h2>' + paragraph(a["learning"]) + '</section><details><summary>Engineering approach and limitations</summary><h3>Approach</h3><ul>' + approach + '</ul><h3>Limitations</h3><ul>' + limits + '</ul></details></article><aside class="artifact-sidebar" aria-label="Source evidence"><div class="sidebar-block"><h2>Original work &amp; evidence</h2><ul>' + links + '</ul></div><div class="sidebar-block"><h2>Verification</h2>' + paragraph(a["verification"]) + '</div><div class="sidebar-block"><h2>Next step</h2>' + paragraph(a["nextStep"]) + '</div><div class="sidebar-block">' + pdf_link("../../") + '</div></aside></div><nav class="artifact-pagination" aria-label="Artifact navigation"><a href="../../ecen340/index.html">← Back to project</a>' + next_link + '</nav></div>'
    page("artifacts/" + a["id"] + "/index.html", a["title"] + " | Joshua Svenson", a["summary"], "../../", body)

subprocess.run([sys.executable, "-B", str(ROOT / "scripts/build-submission.py")], check=True)
manifest = {"contentDate":submission["dateISO"], "artifactIds":[a["id"] for a in artifacts], "publicFiles":sorted(public), "pages":["index.html", "ecen340/index.html", "review.html"] + ["artifacts/" + a["id"] + "/index.html" for a in artifacts]}
(ROOT / "review/build-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Built {len(manifest['pages'])} pages and {len(public)} public files in site/")
