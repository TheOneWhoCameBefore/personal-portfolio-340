"""Build the static public portfolio and its course print view."""
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
HOME = "index.html"
PROJECTS = "projects/index.html"
EXPERIENCE = "experience/index.html"
ABOUT = "about/index.html"
COURSE = "ecen340/index.html"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def esc(value):
    return html.escape(str(value), quote=True)


def paragraph(value):
    return f"<p>{esc(value)}</p>"


def render(template, **values):
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda match: values[match[1]], template)


def figure(media, base):
    src = base + esc(media["src"])
    return f"""<figure class="evidence-figure">
      <img src="{src}" alt="{esc(media['alt'])}">
      <figcaption>{esc(media['caption'])} <a href="{src}">Open full-size figure</a></figcaption>
    </figure>"""


def index_records(records, key, label):
    indexed = {record[key]: record for record in records}
    if len(indexed) != len(records) or any(not SLUG.fullmatch(item) for item in indexed):
        raise ValueError(f"Expected unique, URL-safe {label}")
    return indexed


def project_path(project):
    return project["destination"] + "index.html"


def contacts_for(profile):
    settings = profile["contact"]
    links = {}
    if settings.get("email"):
        email = settings["email"]
        if not re.fullmatch(r"[^@\s/?#]+@[^@\s/?#]+\.[^@\s/?#]+", email):
            raise ValueError("Invalid public contact email")
        links["Email"] = "mailto:" + email
    for key, label, domains in (
        ("linkedin", "LinkedIn", {"www.linkedin.com", "linkedin.com"}),
        ("github", "GitHub", {"github.com"}),
    ):
        if settings.get(key):
            url = urlsplit(settings[key])
            if url.scheme != "https" or url.netloc not in domains or url.path in ("", "/"):
                raise ValueError(f"Invalid public {label} profile URL")
            links[label] = settings[key]
    return links


profile = read("content/profile.json")
projects = read("content/projects.json")
by_slug = index_records(projects, "slug", "project slugs")
experience = read("content/experience.json")
by_experience = index_records(experience, "id", "experience IDs")
contacts = contacts_for(profile)
submission = read("content/final-submission.json")
reflection = read("content/reflections.json")
by_id = index_records(read("content/artifacts.json"), "id", "course artifact IDs")
order = submission["project"]["artifactOrder"]
if len(order) != 4 or len(by_id) != 4 or set(order) != by_id.keys():
    raise ValueError("Expected four unique course artifact IDs in the course order")
artifacts = [by_id[item] for item in order]

pdf = "output/pdf/" + submission["pdf"]
public = {"assets/styles.css", "assets/favicon.svg", "assets/submission.css", submission["cover"]["src"], pdf}
for artifact in artifacts:
    public.add(artifact["media"]["src"])
    public.update(media["src"] for media in artifact.get("secondaryMedia", []))
    public.update(evidence["path"] for evidence in artifact["evidence"])

destinations = set()
featured_orders = set()
for project in projects:
    slug = project["slug"]
    destination = project_path(project)
    if destination in destinations or destination not in {COURSE, f"projects/{slug}/index.html"}:
        raise ValueError(f"Invalid or duplicate destination for {slug}: {destination}")
    destinations.add(destination)
    if not all(project[field].strip() for field in ("title", "summary", "context", "role")):
        raise ValueError(f"Incomplete project description: {slug}")
    if not project["topics"] or any(not topic.strip() for topic in project["topics"]):
        raise ValueError(f"Expected descriptive topics: {slug}")
    media = project.get("media")
    evidence = project.get("evidence", [])
    if project["featuredOrder"] is not None:
        position = project["featuredOrder"]
        if type(position) is not int or position < 1 or position in featured_orders:
            raise ValueError(f"Invalid or duplicate featured position: {slug}")
        featured_orders.add(position)
    if destination != COURSE:
        if not all(project[field].strip() for field in ("problem", "decision", "result")) or not (media or evidence):
            raise ValueError(f"Case study requires a problem, decision, result and evidence: {slug}")
    if media:
        if not media["alt"].strip() or not media["caption"].strip():
            raise ValueError(f"Project media requires alt text and a caption: {slug}")
        public.add(media["src"])
    for item in evidence:
        if not item["label"].strip():
            raise ValueError(f"Project evidence requires a descriptive label: {slug}")
        public.add(item["path"])

if COURSE not in destinations:
    raise ValueError("Expected the EC EN 340 collection in the project catalog")

for section in [*experience, *profile["about"]["sections"]]:
    for slug in section.get("projectSlugs", []):
        if slug not in by_slug:
            raise ValueError(f"Unknown linked project: {slug}")
    if "experienceId" in section and section["experienceId"] not in by_experience:
        raise ValueError(f"Unknown linked experience: {section['experienceId']}")

for item in public:
    path = Path(item)
    allowed = item.startswith("assets/") or item == pdf
    if path.is_absolute() or "\\" in item or ".." in path.parts or not allowed:
        raise ValueError(f"Unsafe public path: {item}")
    source = ROOT / path
    if not source.resolve().is_relative_to(ROOT / path.parts[0]):
        raise ValueError(f"Public path resolves outside its source directory: {item}")
    if not source.is_file():
        raise FileNotFoundError(item)
if SITE.resolve() != SITE or SITE.is_symlink():
    raise ValueError("Refusing to replace a redirected site directory")
if SITE.exists():
    shutil.rmtree(SITE)
SITE.mkdir()
for item in sorted(public):
    target = SITE / item
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / item, target)

layout = (ROOT / "templates/layout.html").read_text(encoding="utf-8")
pages = []


def page(path, title, description, body, active=None):
    base = "../" * path.count("/")
    links = {PROJECTS: "Projects", EXPERIENCE: "Experience", ABOUT: "About"}
    navigation = []
    for route, label in links.items():
        current = ' aria-current="page"' if route == path else ' aria-current="location"' if route == active else ""
        navigation.append(f'<a href="{base}{route}"{current}>{label}</a>')
    if contacts:
        destination = esc(next(iter(contacts.values())))
        navigation.append(f'<a href="{destination}">Contact</a>')
    markup = render(
        layout, TITLE=esc(f"{title} | {profile['name']}"), DESCRIPTION=esc(description),
        BASE=base, NAME=esc(profile["name"]), NAVIGATION="".join(navigation), BODY=body,
        HOME_CURRENT=' aria-current="page"' if path == HOME else "",
        COURSE_CURRENT=' aria-current="page"' if path == COURSE else "",
    )
    target = SITE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(markup, encoding="utf-8")
    pages.append(path)


def topics(project):
    return '<ul class="topics" aria-label="Topics">' + "".join(
        f"<li>{esc(topic)}</li>" for topic in project["topics"]
    ) + "</ul>"


def project_links(slugs, base):
    return "".join(
        f'<p><a href="{base}{project_path(by_slug[slug])}">{esc(by_slug[slug]["title"])}</a></p>'
        for slug in slugs
    )


def project_card(project, base, featured=False):
    media = project.get("media")
    picture = ""
    if media:
        picture = f"""<figure class="project-image">
          <img src="{base}{esc(media['src'])}" alt="{esc(media['alt'])}" loading="lazy">
          <figcaption>{esc(media['caption'])}</figcaption>
        </figure>"""
    description = project["role"] if featured else project["summary"]
    heading = "h3" if featured else "h2"
    return f"""<article class="project-card">
      {picture}
      <div class="project-card-copy">
        <{heading}><a href="{base}{project_path(project)}">{esc(project['title'])}</a></{heading}>
        {paragraph(description)}
        {topics(project)}
      </div>
    </article>"""


def page_heading(title, intro):
    return f'<header class="page-head"><h1>{esc(title)}</h1><p class="intro-copy">{esc(intro)}</p></header>'


def pdf_link(base):
    return f'<a class="button secondary" href="{base}{esc(pdf)}" download>Download the EC EN 340 final portfolio (PDF)</a>'

featured = sorted((project for project in projects if project["featuredOrder"] is not None),
                  key=lambda project: project["featuredOrder"])
featured_cards = "".join(project_card(project, "", featured=True) for project in featured)
library = by_experience["byu-library"]
library_card = ""
if not set(library.get("projectSlugs", [])).intersection(project["slug"] for project in featured):
    library_card = f"""
      <article class="project-card experience-card">
        <div class="project-card-copy">
          <h3><a href="{EXPERIENCE}#{esc(library['id'])}">{esc(library['organization'])} software experience</a></h3>
          <p class="role">{esc(library['role'])}</p>
          {paragraph(library['highlights'][0])}
        </div>
      </article>"""
home = f"""
<div class="container">
  <header class="portfolio-hero">
    <h1>Hi, I’m {esc(profile['name'])}.</h1>
    <p class="intro-copy">{esc(profile['introduction'])}</p>
    <div class="actions">
      <a class="button" href="{PROJECTS}">View projects</a>
      <a class="button secondary" href="{EXPERIENCE}">Explore my experience</a>
    </div>
  </header>
  <section class="portfolio-section home-work">
    <h2>Selected work</h2>
    <div class="project-grid">
      {featured_cards}
      {library_card}
    </div>
  </section>
</div>"""
page(HOME, "Computer engineering and software development", profile["shortBio"], home)

project_summary = "Engineering projects with design decisions, test results, and supporting evidence."
projects_body = f"""
<div class="container">
  {page_heading('Projects', project_summary)}
  <div class="project-grid portfolio-content">{''.join(project_card(project, '../') for project in projects)}</div>
</div>"""
page(PROJECTS, "Projects", project_summary, projects_body)

experience_summary = "Software development at the BYU Library and team leadership with FSY Canada."
experience_entries = []
for entry in experience:
    experience_entries.append(f"""
      <section class="portfolio-section" id="{esc(entry['id'])}">
        <h2>{esc(entry['organization'])}</h2>
        <p class="role">{esc(entry['role'])}</p>
        {paragraph(entry['summary'])}
        {''.join(paragraph(highlight) for highlight in entry['highlights'])}
        {project_links(entry.get('projectSlugs', []), '../')}
      </section>""")
experience_body = f"""
<div class="container">
  {page_heading('Experience', experience_summary)}
  <div class="portfolio-content">{''.join(experience_entries)}</div>
</div>"""
page(EXPERIENCE, "Experience", experience_summary, experience_body)

about_sections = []
for section in profile["about"]["sections"]:
    related = project_links(section.get("projectSlugs", []), "../")
    if "experienceId" in section:
        entry = by_experience[section["experienceId"]]
        related += f'<p><a href="../{EXPERIENCE}#{esc(entry["id"])}">{esc(entry["organization"])} experience</a></p>'
    about_sections.append(f"""
      <section class="portfolio-section">
        <h2>{esc(section['title'])}</h2>
        {''.join(paragraph(value) for value in section['paragraphs'])}
        {related}
      </section>""")
about_sections.append(f'<section class="portfolio-section"><h2>Short bio</h2>{paragraph(profile["shortBio"])}</section>')
if contacts:
    links = "".join(f'<li><a href="{esc(url)}">{esc(label)}</a></li>' for label, url in contacts.items())
    about_sections.append(f'<section class="portfolio-section"><h2>Contact</h2><ul>{links}</ul></section>')
about_body = f"""
<div class="container">
  {page_heading(f"About {profile['name']}", profile['about']['introduction'])}
  <div class="portfolio-content">{''.join(about_sections)}</div>
</div>"""
page(ABOUT, "About", profile["shortBio"], about_body)

case_study = (ROOT / "templates/case-study.html").read_text(encoding="utf-8")
for project in projects:
    path = project_path(project)
    if path == COURSE:
        continue
    media = figure(project["media"], "../../") if project.get("media") else ""
    evidence = "".join(
        f'<li><a href="../../{esc(item["path"])}">{esc(item["label"])}</a></li>'
        for item in project.get("evidence", [])
    )
    body = render(
        case_study, TITLE=esc(project["title"]), CONTEXT=esc(project["context"]),
        SUMMARY=esc(project["summary"]), TOPICS=topics(project), PROBLEM=paragraph(project["problem"]),
        ROLE=paragraph(project["role"]), DECISION=paragraph(project["decision"]),
        RESULT=paragraph(project["result"]), MEDIA=media, EVIDENCE=f"<ul>{evidence}</ul>" if evidence else "",
    )
    page(path, project["title"], project["summary"], body, active=PROJECTS)

def artifact_rows():
    items = []
    for artifact in artifacts:
        items.append(f"""<a class="work-row" href="../artifacts/{esc(artifact['id'])}/index.html">
          <span class="work-number" aria-hidden="true">{artifact['number']:02}</span>
          <img class="work-thumb" src="../{esc(artifact['media']['src'])}" alt="" loading="lazy">
          <div><h3>{esc(artifact['title'])}</h3>{paragraph(artifact['summary'])}
            <div class="meta">{esc(artifact['milestone'])}</div></div>
          <span class="row-arrow" aria-hidden="true">↗</span>
        </a>""")
    return "".join(items)


aims = "".join(f"<h3>{esc(item['name'])}</h3>{paragraph(item['paragraph'])}" for item in reflection["aims"])
reviews = "".join(
    f"<h3>{esc(item['heading'])}</h3>{paragraph(item['source'])}{paragraph(item['paragraph'])}"
    for item in (reflection["revision"], reflection["authorReview"])
)
aim_source = reflection["aimSource"]
course_project = submission["project"]
course = f"""
<div class="container">
  <header class="page-head">
    <div class="breadcrumb"><a href="../{PROJECTS}">Projects</a> / EC EN 340</div>
    <p class="eyebrow">EC EN 340 course portfolio · {esc(submission['term'])}</p>
    <h1>{esc(course_project['title'])}</h1>
    <p class="intro-copy">{esc(course_project['webOverview'])}</p>
    <div class="actions">
      <a class="button" href="#artifacts">Explore the engineering evidence</a>
      {pdf_link('../')}
    </div>
  </header>
  {figure(submission['cover'], '../')}
  <nav class="course-nav" aria-label="Collection navigation">
    <a href="#artifacts">Four artifacts</a>
    <a href="#design-journey">Design Journey</a>
    <a href="#byu-aim">BYU Aims</a>
    <a href="#revision">Revision</a>
    <a href="#ai-disclosure">AI disclosure</a>
    <a href="../review.html">Print view</a>
  </nav>
  <section class="course-artifacts" id="artifacts">
    <h2>Engineering evidence</h2><div class="work-list">{artifact_rows()}</div>
  </section>
  <section class="journey-section" id="design-journey">
    <h2>Design Journey</h2>
    <div class="journey-copy">
      {''.join(paragraph(value) for value in reflection['paragraphs'])}
      <h3>Next step</h3>{paragraph(reflection['nextStep'])}
    </div>
  </section>
  <section class="journey-section" id="byu-aim">
    <h2>BYU Aims</h2>
    <div class="journey-copy">{aims}
      <p><a href="{esc(aim_source['url'])}">{esc(aim_source['title'])}</a></p>
    </div>
  </section>
  <section class="readiness-section" id="revision">
    <h2>Revision and review</h2>{reviews}
    <section class="disclosure" id="ai-disclosure">
      <h3>AI disclosure</h3>{paragraph(reflection['ai']['disclosure'])}
    </section>
  </section>
</div>"""
page(COURSE, f"{course_project['title']} · EC EN 340", course_project["webOverview"].split(". ", 1)[0] + ".", course, active=PROJECTS)

for index, artifact in enumerate(artifacts):
    sections = "".join(
        f'<section class="artifact-section"><h2>{title}</h2>{paragraph(artifact[key])}</section>'
        for title, key in (("The problem", "problem"), ("My contribution", "contribution"), ("Result", "result"))
    )
    figures = "".join(figure(media, "../../") for media in [artifact["media"], *artifact.get("secondaryMedia", [])])
    approach = "".join(f"<li>{esc(value)}</li>" for value in artifact["approach"])
    limits = "".join(f"<li>{esc(value)}</li>" for value in artifact["limitations"])
    links = "".join(
        f'<li><a class="evidence-link" href="../../{esc(item["path"])}">{esc(item["label"])}</a>'
        f'<span class="small">{esc(item["kind"])}</span></li>'
        for item in artifact["evidence"]
    )
    if index + 1 < len(artifacts):
        following = artifacts[index + 1]
        next_link = f'<a href="../{esc(following["id"])}/index.html">Next: {esc(following["title"])} →</a>'
    else:
        next_link = f'<a href="../../{COURSE}#design-journey">Read the Design Journey →</a>'
    body = f"""
<div class="container">
  <header class="page-head">
    <div class="breadcrumb">
      <a href="../../{PROJECTS}">Projects</a> /
      <a href="../../{COURSE}">{esc(course_project['title'])}</a>
    </div>
    <p class="eyebrow">{esc(artifact['milestone'])}</p>
    <h1>{esc(artifact['title'])}</h1>
    <p class="intro-copy">{esc(artifact['opening'])}</p>
  </header>
  <div class="artifact-layout">
    <article class="artifact-main" aria-label="Engineering explanation">
      {sections}{figures}
      <section class="artifact-section"><h2>What I learned</h2>{paragraph(artifact['learning'])}</section>
      <details>
        <summary>Engineering approach and limitations</summary>
        <h3>Approach</h3><ul>{approach}</ul>
        <h3>Limitations</h3><ul>{limits}</ul>
      </details>
      <section class="artifact-section"><h2>Ability demonstrated</h2>{paragraph(artifact["demonstrates"])}</section>
    </article>
    <aside class="artifact-sidebar" aria-label="Source evidence">
      <div class="sidebar-block"><h2>Original work &amp; evidence</h2><ul>{links}</ul></div>
      <div class="sidebar-block"><h2>Verification</h2>{paragraph(artifact['verification'])}</div>
      <div class="sidebar-block"><h2>Next step</h2>{paragraph(artifact['nextStep'])}</div>
      <div class="sidebar-block">{pdf_link('../../')}</div>
    </aside>
  </div>
  <nav class="artifact-pagination" aria-label="Artifact navigation">
    <a href="../../{COURSE}">← Back to the laser tag project</a>{next_link}
  </nav>
</div>"""
    path = f"artifacts/{artifact['id']}/index.html"
    page(path, artifact["title"], artifact["summary"], body, active=PROJECTS)

subprocess.run([sys.executable, "-B", str(ROOT / "scripts/build-submission.py")], check=True)
pages.append("review.html")
manifest = {
    "contentDate": submission["dateISO"],
    "artifactIds": order,
    "publicFiles": sorted(public),
    "contactLinks": list(contacts.values()),
    "pages": pages,
}
(ROOT / "review/build-manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(f"Built {len(pages)} pages and {len(public)} public files in site/")
