# Portfolio evaluation and restructuring plan

## What works today

The laser tag work is the strongest starting point for the public portfolio. A reader can follow one engineering decision from a failed board through schematic inspection, corrected routing, fabrication and retest. Josh identifies his own contribution and credits his lab partner. Board photographs, annotated layouts and downloadable measurements let a technical reader inspect the work. The introduction explains how a player's pulse rate identifies a shot, giving even a reader unfamiliar with electronics a reason to care about the circuit.

For EC EN 340, the December 4 review maps the eight-page final PDF to an introduction, four artifacts, a Design Journey, two BYU Aims, feedback and revision, and an AI disclosure. The corrected-board story spans three pages but counts as one artifact. The review records successful checks of the five cover links and printed page numbers. Preserve the distinctions among simulation, breadboard measurement and replacement-board measurement, including unknown test conditions. The review still lists Josh's wording and attribution check and the course upload location and receipt as open. Resolve these against the actual assignment and submission portal by the recorded December 10, 2026, 10 p.m. MST deadline. This evaluation uses the repository's criteria and verification records. Instructor grading, current portal status and a live deployment were not independently verified.

## Where a first-time visitor gets stuck

| Current experience | Consequence | Change |
| --- | --- | --- |
| Both hero actions lead to the course project or its final PDF. The Work link leads to four numbered stages of the same project. | An employer interested in production software has no route to the BYU Library work. A student project looks like the whole portfolio. | Feature distinct projects on Home. Put the four stages inside the laser tag project. Label the course PDF at the point where a reader wants it. |
| About repeats the hero introduction. Every artifact opens with the same first sentences from the receiver overview. | A reader following a deep link must read generic context before learning what Josh did on that page. | Give About the supplied narrative. Give each artifact one sentence explaining its particular question and one identifying its place in the system. |
| The header and footer emphasize EC EN 340. The contact fields are empty. | A visitor must recognize a course code to choose a link, and has no clear next step after reading. | Use descriptive project titles, keep a plainly labeled course link, and show a verified professional contact destination when Josh supplies one. |
| The builder assumes exactly four artifacts and the submission's cover image. Both builders read the same profile for personal and course-specific prose. | Changing the biography can accidentally replace the receiver explanation on the printable cover. Adding a fifth independent project conflicts with a course-specific build rule. | Give the public project catalog and the course submission separate inputs and validation rules. |

## Navigation and first impression

Use **Josh Svenson** as the home link and public display name. Keep **Joshua Svenson** on the academic submission. The main navigation should read **Projects**, **Experience**, and **About**. Add **Contact** when it leads to a real email address or professional profile. In the footer, link directly to **EC EN 340 course portfolio**. These labels serve visitors who arrive on an interior page as well as those who start at Home.

- **Home** — Open with “Hi, I’m Josh Svenson.” Use the supplied hero paragraph in full. Follow it with **View projects** and **Explore my experience**. Feature three distinct entries once they have material to show: the handheld console, the BYU Library software work and the laser tag electronics. Give each one a picture or concrete piece of evidence, a plain-language title, and one sentence about Josh's contribution. Until then, publish the evidenced work and introduce other work through Experience or About.
- **Projects** at `/projects/` — Use one browsable list. Each card should explain what was built and why somebody would use it. Small labels such as Hardware, Software, Infrastructure and Community can overlap. Record coursework, employment or personal work as context on the detail page. Add filtering only when the list becomes hard to scan. Keep ordinary links usable on small screens and by keyboard.
- **Experience** at `/experience/` — Lead with the BYU Library role, the multi-app Angular 18 to 20 migration and the extraction of reusable search libraries. Explain who uses the applications and what Josh owned. Follow with FSY Canada counseling and Assistant Coordinator work, including team leadership, campus logistics and the scheduling problem that led to a web app. Link each entry to its case study when available.
- **About** at `/about/` — Use the supplied opening paragraph and the three supplied sections in order: Hardware & Embedded Systems, Full-Stack Software & Self-Hosted Infrastructure, and Leadership & Life Outside the Lab. Link selected mentions to actual project pages. Keep running, drone filming, printing and board games here even when they have no case study. Use the supplied third-person short bio for a recruiter summary and page metadata.
- **Laser tag electronics and course portfolio** at the existing `/ecen340/` — Make this the canonical project destination from Projects and from the footer. Open with how the receiver recognizes a player, what failed on the first board, what Josh corrected and what the retest showed. Then provide two clear paths: **Explore the engineering evidence** and **Download the EC EN 340 final portfolio (PDF)**. Keep the four artifacts in order, the reflection and BYU Aims anchors, revision history, AI disclosure and print view. Existing artifact URLs remain valid.

## Editorial backlog

| Entry | Opening question or contribution | Material to prepare |
| --- | --- | --- |
| Handheld retro gaming console | How do a Pi Zero 2 W, battery monitor, amplifier and enclosure fit into a usable handheld? | Enclosure and assembled-board photos, a labeled KiCad view and one packaging or power decision. |
| BYU Library applications | How did Josh lead upgrades across multiple applications and extract a shared campus search library? | A publishable before-and-after architecture sketch and a concrete example of reuse. Include Angular, Django and Spring Boot where each actually applies. |
| Laser tag receiver and transmitter | What caused the first board to fail, and how did Josh verify the replacement? | Reuse the existing board images, routing markup, scope data and PDF. |
| FPGA raycaster | How does a Basys 3 draw a 2.5D scene with distance fog on a VGA display? | A frame capture and a short walkthrough from ray distance to pixel color. |
| Homelab and archival tools | What runs on the Dell PowerEdge R430, and how do Docker, Tailscale, local models and Python jobs fit together? | A simplified service diagram and one archival workflow. |
| Twilight Imperium game tracker (ti4bot) | How do six players record live game state on phones and supply it to an LLM? | One mobile screen and a sample turn traced through React, FastAPI and SQLite. |
| FSY Canada schedule app | What information did staff need during events, and how did the static app deliver it? | A sample schedule, interface image and a firsthand account of its use. |
| Embedded and creative work | What behavior did an ESP32 state machine control, or what problem did a printed part solve? | Add individual entries when a demo, part photo or other result can tell a complete story. Use the same format for a future film or community project. |

A short case study needs a problem, Josh's role and collaborators, one consequential decision, an observable result and evidence. Use a captioned image or sample workflow when a public repository is unavailable. The catalog above is based on Josh's supplied descriptions. Collect images, links and results before publishing detailed claims, especially workplace outcomes.

## Implementation sequence

1. **Finish the course handoff.** Use FINAL-SUBMISSION-PLAN.md for its existing delivery tasks. Check the reviewed PDF hash against review/final-pdf-validation.json, settle attribution and confirm submission separately from website publication. Keep the final PDF, print route, artifact deep links and course anchors as regression fixtures.
2. **Untangle content before changing copy.** Move the reviewed cover name, introduction and receiver overview into the submission data. Update scripts/build-submission.py and the course renderer in scripts/build-site.py to read those fields explicitly. Compare the rendered cover and course overview with the reviewed versions. Then give content/profile.json the public name, supplied hero, structured About sections, short bio and verified contact links. Keep the reviewed PDF as the downloadable artifact.
3. **Add a catalog to the current static build.** Introduce content/projects.json with a stable slug, title, summary, topics, context, role, destination, featured order and optional media for each published entry. The laser tag record points at its existing course route. Generate other detail pages at /projects/<slug>/ using a shared case-study template. Validate unique slugs, real destinations and published assets. Keep the four-artifact constraint in the course collection. Extend the existing asset allowlist from published records. Keep the Python build and Netlify publish directory.
4. **Ship the new entry points together.** Update templates/layout.html and scripts/build-site.py for the navigation, footer, Home, Projects, Experience and About. Give each page a descriptive title, heading, active navigation state and route back to Projects where relevant. Publish the first cross-domain examples as evidence becomes available. A future addition should require a content record and its assets without edits to the global navigation or build logic.
5. **Verify three visitor journeys.** From a fresh build, run scripts/validate.py and scripts/validate-http.py, and extend scripts/browser-check.mjs to include the new page types at 320, 390 and 1440 pixels. Check keyboard focus, skip navigation, descriptive links, readable captions, image alternatives, deep links and PDF hash. Repeat the journeys below with a reader unfamiliar with the course.

| Starting point | Task | Acceptance check |
| --- | --- | --- |
| Employer on Home | Identify Josh's current role, inspect a hardware decision and find production software experience. | Both disciplines are visible on Home, and either example is reachable within two link selections. A published contact method is reachable from each page once supplied. |
| Grader on Home | Find the course submission and supporting material. | One footer link reaches the collection. Its PDF, four ordered artifacts, Design Journey, BYU Aims and disclosure are easy to locate. The reviewed PDF opens directly. |
| Visitor on an artifact from a shared link | Explain what the device does, what Josh contributed and where to explore his other work. | The page explains the engineering question in ordinary language, links to its project overview, and offers Projects in the global navigation. |

Repository evidence: README.md, FINAL-SUBMISSION-PLAN.md, review/final-submission-review.md, content/profile.json, templates/layout.html, scripts/build-site.py and scripts/build-submission.py. Browser and PDF results above are prior recorded checks. This planning review did not rerun them.


## Implementation handoff

December 7, 2026. The local site now has Home, Projects, Experience, and About. It uses the supplied hero, About narrative, and short bio. Home features the evidenced laser tag project and links to the BYU Library experience. The Projects catalog and shared case study template support new entries through content and assets. The existing EC EN 340 collection and artifact routes have a shorter project opening and individual artifact introductions. The academic cover and receiver overview live in the submission data.

The fresh build produced 10 pages and 16 public files. Static validation checked 164 references. The HTTP check served the file URLs and nine directory URLs. Browser checks covered 320, 390, and 1440 px and exercised 27 skip links. Opening all ten pages directly from disk also passed. The three visitor paths were checked against the generated pages, and a temporary catalog entry verified case study rendering, evidence publication, and contact navigation.

The reviewed eight-page PDF passed validation, including its five cover links and measurement checks. The local download matches SHA-256 `3005a3e20699f3e20df1acd49fa43f8c869467ba2795616019aeed00f12d7248`. The print HTML matches the pre-change build byte for byte.

Still open are Josh’s review of wording and partner attribution, confirmation of the course upload location and receipt by December 10, 2026 at 10:00 p.m. MST, and a repeat of the visitor paths with a reader unfamiliar with the course. The handheld and BYU Library case studies are waiting for publishable evidence. Contact navigation will appear when an approved address or profile is supplied. The restructured site has been built and verified locally.
