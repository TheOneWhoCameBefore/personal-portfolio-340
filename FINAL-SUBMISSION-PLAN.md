# Final submission plan — Joshua Svenson’s engineering portfolio

**Destination:** An employer can visit joshsvenson.com, understand the engineering problem, inspect Joshua’s contribution, and download a PDF that tells the same story on its own. The course collection remains easy for an instructor to find. The recorded course deadline is December 10, 2026 at 10:00 p.m. MST. Confirm the submission channel separately. The PDF can be delivered even if domain setup is pending.

**Starting point:** Commit `e8ff5ba` preserves the completed seven-page December PDF, ten-page Checkpoint 2 submission, analysis record, and original plan. The December work established the measurements. The November draft made the problem, contribution, and learning explicit. Use December for technical claims and November to recover the questions that made each artifact intelligible.

## Working from a fresh chat

Ask “Please complete Phase N of FINAL-SUBMISSION-PLAN.md and test it.” Work from the repository root. Read the requested phase, the preceding handoff, and the named inputs. Complete that phase, run its checks, correct failures, then update its row below with changed paths, actual test results, and any remaining dependency. Commit the phase and its handoff together. Record a failed or unavailable check explicitly. Stop at the phase boundary. On the BYU network share, if Git reports dubious ownership, use the path-specific `git -c safe.directory=...` value printed by Git for this checkout.

| Phase | State | Handoff |
|---|---|---|
| 1. Explain the system | Complete | Updated `content/profile.json`, `content/final-submission.json`, and `content/artifacts.json`. All three parsed in PowerShell and Python. The five reader questions and December PDF regression check passed. Phase 2 revises the artifact accounts. Phases 3 and 4 wire the shared opening and sequence into the PDF and site. |
| 2. Explain the engineering decisions | Complete | Revised `content/artifacts.json` and `content/reflections.json`. JSON parsing, source hashes, evidence reruns, exact figure matches, and the in-memory print build passed. The handoff records the passage and evidence checks. Phase 3 needs a fresh PDF export and validator update. |
| 3. Produce the employer PDF | Complete | Updated the print builder, template, CSS, outline, export footer, and validator. Exported `output/pdf/Joshua-Svenson-ECEN340-Final-Portfolio.pdf` and updated both validation records. All five contents links, PDF and static validation, and visual checks of all eight pages passed. Joshua’s review of revised personal wording and attribution is pending. |
| 4. Build the public site | Complete | Portable Linux build, public-file inventory, HTTP delivery and responsive browser checks passed. Full-size figure links support mobile inspection. Personal wording and attribution review remains pending. |
| 5. Deploy from GitHub to Netlify | Complete | Joshua completed manually |
| 6. Connect the domain and verify delivery | Complete | Joshua comp |

## Phase 1 — Give the reader a system to picture

1. Read the covers and first artifact in both PDFs, `content/profile.json` (especially `about`), `content/artifacts.json`, and `review/final-submission-review.md`. Reuse Joshua’s voice and the photograph of the two boards. Explain why there are two boards and what question their comparison raises.
2. Draft a short project introduction in the shared content. Start with the physical task. In this laser tag system, light pulses carry player tones. A photodiode converts light into a small current. The receiver must amplify useful tones and suppress interference so the tones can be distinguished. Introduce the constraints when the reader needs them. Describe where Joshua worked with a partner and where he made a design decision.
3. Arrange `content/final-submission.json` and the shared project copy around three receiver questions: can the circuit isolate the tones in simulation, what appears when it is built on a breadboard, and why did the first fabricated board fail? Introduce the LED study as a separate question on the emitting side. Use meaningful titles first and course identifiers as secondary references. Keep existing artifact IDs stable for links. Capture the intended reading order and entry point for each medium in this phase’s handoff.

**Test and finish.** Parse every edited JSON file. Read the proposed opening and headings alone, without the course labels. Write down the answers and quote the sentence that supplies each one: What is the system for? What reaches the receiver? What must it reject? What did Joshua do? Where does the LED fit? Revise any answer that depends on prior course knowledge. Deliver the tested source copy for both builders.

### Phase 1 handoff

Both builders can use `content/profile.json` `about` for the project opening and `content/final-submission.json` `cover` for the two-board photograph, alt text, and caption. Use `project.title` for the project heading and resolve `project.artifactOrder` against the stable IDs in `content/artifacts.json`. Use the artifact titles first and milestones as secondary labels.

- **PDF.** Start on the opening spread with Joshua's profile, the project opening, and the board comparison. The contents send readers through receiver simulation, breadboard testing, and the first board's fault and replacement retest as one account. Follow with the transmitter LED study and then Design Journey. The current `outline` describes the exported seven-page December PDF and supplies its page numbers until Phase 3 updates the print outline.
- **Website.** Feature the board comparison on the home page and link to the project overview at `ecen340/index.html`. Start the overview with the shared opening and photo, then link to the four artifact pages in the same order. Give direct artifact visitors a short system introduction and a route back to the project overview.

Read the project opening, caption, and four headings with the course and milestone labels omitted. All five questions can be answered from the opening.

| Reader question | Answer | Sentence in the opening |
|---|---|---|
| What is the system for? | Identify the player who fired a laser tag shot. | “A laser tag receiver needs to tell which player fired when a shot hits its light sensor.” |
| What reaches the receiver? | Light pulses whose rate identifies the player. The sensor converts them to a small current. | “The transmitter sends pulses of light at a rate that identifies the player.” “A light sensor called a photodiode turns those pulses into a small electrical current.” |
| What must it reject? | Lighting interference near 20 kHz, so the player tones can be distinguished. | “The receiver has to amplify the player tones and suppress lighting interference near 20 kHz so it can tell the tones apart.” |
| What did Joshua do? | He modeled the receiver with his partner, added and tuned the filter, shared bench testing, then diagnosed the first board and ordered a revised layout. | “My lab partner and I modeled the receiver together, and I added and tuned the filter that targets the interference.” “We built and tested the receiver on a breadboard and on both fabricated boards.” “I traced the first board’s failure to connections tied to the wrong voltage, corrected the layout, and ordered a replacement.” |
| Where does the LED fit? | The transmitter LED emits the pulses. The study tested whether a model could predict its current. | “On the transmitting side, we measured the LED that sends the light pulses to see how well a diode model could predict its current.” |

PowerShell `ConvertFrom-Json` and the print builder's Python `read_json` parsed all three edited files. The source check resolved all four IDs in order, verified the original milestone labels and evidence fields, and found the board photo. The existing print cover function rendered the photo caption and all six baseline links. The existing PDF validator passed with its report captured in memory and verified all six named destinations and the measurement sources in the seven-page December PDF. November pages 1–3 and December pages 1–2 were read from text extraction and inspected as Poppler renders. Full rendering checks for the revised PDF and website belong to Phases 3 and 4.

## Phase 2 — Make the evidence show Joshua’s judgment

1. Revise `content/artifacts.json` against `review/final-measurements.json`, the December review, and the earlier PDF. For each artifact, establish the problem before the result, show a decision Joshua made, point to something observable in a figure, and explain what he could conclude or changed next. Distinguish shared bench work from individual design and analysis. Use short descriptive subheads where they help. Give each artifact enough context to work when opened directly.
2. Use the following questions to write the four accounts. Keep each result’s source, conditions, interpretation, and principal limitation beside its figure.

| Artifact | Evidence and explanation the reader needs |
|---|---|
| Receiver model | Explain why a notch filter helps keep interference out of the amplified signal. Identify the two modeled nodes being compared. Joshua added and tuned the twin-T filter in the shared model. The 77 dB modeled reduction at 20 kHz answers the rejection question. The 6.67 dB modeled variation across the player band explains the remaining tradeoff against the 3 dB target. |
| Breadboard | Explain what building the model with physical components could reveal. Identify Joshua’s component checks and scope recording. Use the 3.16 V sample peak and visible plateau in scope_20 to teach the reader how to read the trace. Describe the missing stage measurements that would distinguish possible causes. The three-tone spread is specific to this capture. |
| PCB diagnosis and retest | Keep diagnosis and retest together as one artifact. Show the steady output, Joshua’s trace from schematic to misreferenced pins, and the difference between ground and the intended mid-supply reference. Explain his repair options, reroute and reorder decision, then the partners’ assembly and retest. Use the board photo, a marked connection, and r26 to connect the change to the recovered tones. Distance and exact probe point remain unconfirmed. |
| Transmitter LED | Introduce the practical question of predicting current through the light source. Explain how two scope voltages and a nominal 10 Ω resistor yield diode voltage and current. Compare fit predictions with the 5 V bench readings, label the extrapolated point, and explain what confidence the comparison supports. Verify personal and shared roles from the artifact record. |

3. Update `content/reflections.json`. Show how discovering the board fault changed Joshua’s pre-order checks. Tie concrete actions to Intellectually Enlarging and Character Building, preserve instructor and author feedback separately, and update the AI disclosure to describe actual assistance and personal checks.

**Test and finish.** For all four artifacts, record the exact passage for problem, individual contribution, result, revision or learning, and demonstrated skill. Trace one headline value per artifact to its figure and source record, including units and hardware revision. Read the final sentence of each section beside the first sentence of the next. Repair unexplained jumps. Preserve unresolved measurement limits in the copy.

### Phase 2 handoff

Keep the problem and individual contribution ahead of the result. Keep the annotated schematic, routing detail, and replacement spectrum in the same PCB account, even if it spans multiple PDF pages. Put the 5.0 V LED comparison beside the I–V figure and label the 270 Ω prediction as an extrapolation. The existing `revision` record carries instructor feedback. Render the separate `authorReview` record alongside it in both builders. Joshua’s review of the new first-person copy and attribution is pending.

#### Exact passages checked

**Can the receiver pick out player tones in simulation?**

- Problem — “A laser tag receiver identifies the player from the rate of light pulses hitting its photodiode. On a 3.3 V supply with two amplifier stages, we needed to amplify the 1.25–3.636 kHz player tones while keeping stronger lighting interference near 20 kHz out of the second stage.”
- Individual contribution — “My lab partner and I built the Qucs-S receiver model together. I chose to put a twin-T notch between the amplifier stages and tuned its resistors and capacitors to suppress the interference before the second stage amplified the signal.”
- Result — “The dip marked at 20 kHz shows a 77.0 dB modeled reduction from the first-stage output to the notch output. Across 1.25–3.636 kHz, the full receiver’s modeled output voltage per unit of input current varies by 6.67 dB, above the lab’s 3 dB target. Players at different tone frequencies could produce uneven output levels even at the same input current.”
- Revision or learning — “The depth of the notch told me how well the model rejected the interference. The player-band spread gave me a second check and a reason to see how the circuit behaved with real parts.”
- Demonstrated skill — “I used the intermediate nodes to isolate the filter’s effect and checked the full input-to-output response against the player-band target.”

**What did we see when we tested the breadboard receiver?**

- Problem — “The laser tag receiver turns pulses from a test laser into electrical tones. Building the modeled circuit on a breadboard let us see how actual part values and the limits of the physical amplifier affected that waveform.”
- Individual contribution — “My lab partner and I assembled the breadboard. I measured the available resistors and capacitors, chose parts close to the model values, and recorded and checked the oscilloscope exports.”
- Result — “In the first 5 ms shown from scope_20.csv, the highest CH1 sample is 3.16 V. The tops of several cycles flatten near 3.14 V. A rectangular FFT of the full capture gives 350, 349, and 369 mV RMS at the three player tones, a 0.48 dB spread for this capture.”
- Revision or learning — “I initially treated the 3.45 V axis limit as a reading. Checking the CSV gave me the 3.16 V sample peak and showed why I should save the stage voltages and scope settings when I need to explain a waveform.”
- Demonstrated skill — “I checked actual component values against the simulation, captured the physical response, and went back to the raw samples to verify what the graph showed.”

**Why did the first receiver board fail?**

- Problem — “We moved the laser tag receiver from the breadboard onto a fabricated board and expected to see player-tone peaks. My lab partner and I populated and tested the class-order board, but the scope showed a steady line. A classmate called attention to the display, and after checking the bench setup I went back to the KiCad schematic.”
- Individual contribution — “My lab partner and I drew the KiCad schematic together, and I laid out the PCB with input from my partner. I traced the fault from the schematic to the routed pins, corrected the connections, and chose to reorder. My lab partner and I soldered and tested the replacement together.”
- Result — “The replacement arrived one day before the deadline. On the retest, the receiver spectrum showed peaks near 1,250, 2,000, and 3,636 Hz. In the saved r26.csv capture, even the weakest player peak (355 mV RMS) stands 207 mV above the largest bin outside the player-tone bands.”
- Revision or learning — “I can now follow a bias connection from the model through the schematic to the physical pin. On the next board I’ll make that check before ordering and document the input for the retest.”
- Demonstrated skill — “I traced a bench symptom to specific PCB connections, weighed repair options on a deadline, and used the retest to check whether the receiver recovered the player tones.”

**Can a model predict the transmitter LED current?**

- Problem — “The transmitter’s LED sends the pulses that the laser tag receiver detects. To choose a series resistor for a target current, we needed to know how much voltage the LED drops as the current changes.”
- Individual contribution — “My lab partner and I shared the LED sweep and bench testing. While we were troubleshooting, I identified two damaged resistors.”
- Result — “At 5.0 V the scope-only fit predicts 10.81 mA with 270 Ω and 113.26 mA with 22 Ω. The Lab 4 report records 11.0 and 116.0 mA, respectively. The 22 Ω comparison checks the fit within the measured range. The 270 Ω comparison is an extrapolation below it.”
- Revision or learning — “The two comparisons give me some confidence in using the curve to choose a resistor near the tested conditions. The sense-channel offset affects both calculated quantities, so next time I would check both scope zeroes and measure the sense resistor before fitting.”
- Demonstrated skill — “I checked components during troubleshooting and learned to turn two scope voltages into the current and voltage a diode model needs.”

#### Headline values traced

| Artifact and figure | Source, units, and hardware |
|---|---|
| Receiver model, `notch.svg` | The marked −77.0 dB at 20 kHz is a 77.0 dB reduction. `simulation.notch_db_at_20000_hz` is −77.00169464271367 dB. The Lab 3 Milestone 1 archived deck was rerun in ngspice 45.2 with the MCP6001-family model, comparing `notch_out` with `s1_out` at 40 nA AC input with DC bias retained. This is the pre-breadboard model. |
| Breadboard, `breadboard.svg` | The labeled 3.16 V maximum rounds `breadboard_receiver.window_0_to_5_ms.max_v` (3.16482416 V). The source is the 0–5 ms CH1 time block of `scope_20.csv` from the breadboard tested with the lab laser. The repeated upper plateau is visible. The exact probe point and optical conditions remain unconfirmed. |
| PCB retest, `pcb-spectrum.svg` | The labeled 3,636 Hz peak is approximately 355 mV RMS. `pcb_receiver.rectangular` gives 3,636.218 Hz and 0.355091 V RMS from `r26.csv` CH1 on the replacement PCB. The original and replacement KiCad files confirm the marked net changes. Optical distance and probe point remain unconfirmed. |
| Transmitter LED, `led-iv.svg` and adjacent 5.0 V comparison | The red curve is the `scope_0.csv` scope-only fit for the Lab 4 LED bench fixture. Solving along that curve for the 5.0 V, 22 Ω series circuit yields 113.26 mA from `led.bench_comparison`, versus the 116.0 mA DMM reading on page 8 of the Lab 4 report. The DMM point is a comparison to the plot. The Lab 4 fixture is distinct from both receiver builds. The 270 Ω prediction is extrapolated below the plotted fit range. |

#### Sequence and validation

- Read each account from its opening through its closing next step, then read the adjacent opening in sequence. The model closes with an assembled-receiver sweep and the breadboard opens with the move to physical parts. The breadboard closes by carrying its test records into the fabricated comparison, and the PCB opens with that build and the steady output. The PCB closes with a fabrication and receiver-test check, and the LED opening explicitly shifts to the transmitter and the current that produces the pulses. The LED closes with a better DC measurement and Design Journey opens by reflecting on the semester’s circuit work.
- PowerShell `ConvertFrom-Json` and Python `read_json` parsed both edited files. The source check verified the artifact order, five passages per artifact, figure alt text and captions, evidence and source paths, both BYU Aims, and the distinct feedback records. All five measurement-source SHA-256 hashes and the three public capture copies matched.
- Reran the archived model in ngspice, reanalyzed the breadboard and replacement CH1 captures, refit the LED sweep, and checked pad mappings in both PCB revisions. The results matched `review/final-measurements.json`. The four SVG plots regenerated in a temporary folder matched the committed figures byte for byte. Read the Checkpoint 2 and December PDF text and checked the December PCB and LED figures in Poppler renders.
- The existing print builder generated HTML in memory and included all four problem statements and the revised disclosure. The December PDF validator passed with the original reflection from `8df6a80` and all six destinations resolved. When run with the revised Phase 2 source, its sole failure was the revised disclosure absent from the existing December PDF. Phase 3 rebuilds the PDF, integrates both feedback records, and updates the layout and validator. Phase 4 integrates the same content into the site.

## Phase 3 — Produce a PDF that stands on its own

1. Update `scripts/build-submission.py`, `templates/submission.html`, `assets/submission.css`, and the print outline to consume the revised content. Carry the project introduction onto the opening spread. Place an explanation of the engineering question before each plot. Caption each figure with what to look at and why it matters. Allow more pages when a board detail, axis, or explanation needs room.
2. Build and export using the local commands in `README.md`. Update `scripts/validate-submission.py` and related validation to match the new destinations and pagination while retaining the source, measurement, and attribution checks. Preserve the December baseline in Git and the Checkpoint 2 PDF as a reference.
3. Open the exported final PDF directly. Follow every contents link and render every page. Inspect figures, labels, page breaks, contrast, and footers at ordinary reading size. Read the introduction through the first plot in sequence, then open the LED section by itself.

**Test and finish.** Run the PDF validator, verify every contents page number, and repeat the Phase 1 reader questions using only the exported pages. For every artifact, identify one supported conclusion and who did the work. Record export path, page count, hash, and pages inspected. Obtain Joshua’s review for personal wording when available and record its actual status. This PDF is the course deliverable if hosting takes longer.

### Phase 3 handoff

Exported `output/pdf/Joshua-Svenson-ECEN340-Final-Portfolio.pdf` in Chrome. The tagged A4 PDF has 8 pages and 1,569,205 bytes. SHA-256 is `3005a3e20699f3e20df1acd49fa43f8c869467ba2795616019aeed00f12d7248`.

- Rebuilt with `scripts/prepare-final-evidence.py`, `scripts/build.ps1`, and `scripts/export-review.ps1`. Both `scripts/validate.py` and `scripts/validate-submission.py` passed. The evidence rerun left the tracked figures and measurement record byte-for-byte identical. Static validation covered seven HTML views and 123 local references. The direct-file browser test passed with the home, collection, PCB, and print views.
- Opened the PDF directly with pypdf and followed its five contents annotations to simulation (2), breadboard (3), PCB diagnosis (4), transmitter LED (7), and Design Journey (8). Each resolved to the printed number. Validation also checked all five measurement source hashes, hardware assignments, artifact attribution, and separate feedback records. Initial exports had spillover pages. The inspected export fits the eight-page outline.
- Rendered pages 1–8 at 125 dpi with Poppler and inspected each page’s figures, axis and connection labels, page breaks, contrast, and footers. Read pages 1–2 through the first plot. Opened page 7 by itself and checked that it explains the transmitter’s role, the sense resistor and scope channels, and the extrapolated 270 Ω prediction alongside the plot and bench comparison.
- The December baseline is in `e8ff5ba`. `output/pdf/Joshua-Svenson-Checkpoint-2-Submission.pdf` retained SHA-256 `ef8d9cb811d0cb5c25401d32f0f029ea3fb3961fbcbc2d808f01d3cb6acf3dc0`. Joshua’s documented November review and December capture identification appear on page 8. His review of the revised first-person wording and attribution is pending. The course upload location and receipt are pending. Phase 4 can use the verified PDF above.

#### Reader questions checked on the exported cover

| Question | Answer | Sentence on PDF page 1 |
|---|---|---|
| What is the system for? | Identify the player who fired a laser tag shot. | “A laser tag receiver needs to tell which player fired when a shot hits its light sensor.” |
| What reaches the receiver? | The transmitter sends light pulses at the player’s rate. The photodiode converts the pulses to current. | “The transmitter sends pulses of light at a rate that identifies the player.” “A light sensor called a photodiode turns those pulses into a small electrical current.” |
| What must it reject? | Lighting interference near 20 kHz. | “The receiver has to amplify the player tones and suppress lighting interference near 20 kHz so it can tell the tones apart.” |
| What did Joshua do? | Modeled the receiver with his partner, tuned the filter, shared hardware testing, and diagnosed and rerouted the board. | “My lab partner and I modeled the receiver together, and I added and tuned the filter that targets the interference.” “We built and tested the receiver on a breadboard and on both fabricated boards.” “I traced the first board’s failure to connections tied to the wrong voltage, corrected the layout, and ordered a replacement.” |
| Where does the LED fit? | It emits the transmitter pulses. Its current was the subject of the separate LED study. | “On the transmitting side, we measured the LED that sends the light pulses to see how well a diode model could predict its current.” |

#### Evidence and attribution checked on the exported pages

| Pages | Supported conclusion | Work described on the page |
|---|---|---|
| 2 | The modeled notch reduced the 20 kHz signal by 77.0 dB between stages, and the modeled player-band variation was 6.67 dB against a 3 dB target. | Joshua and his partner built the model. Joshua chose the filter placement and tuned the component values. |
| 3 | The breadboard capture peaked at 3.16 V and showed a repeated plateau near 3.14 V. The saved trace leaves the cause open. | The partners assembled the breadboard. Joshua checked and selected components and recorded and checked the scope exports. |
| 4–6 | The first board tied the reference connections to ground, and the replacement recovered all three player tones in the saved test. The weakest peak stood 207 mV above the largest bin outside the tone bands. | The partners drew the schematic, populated and tested the first board, and assembled and retested the replacement. Joshua laid out the PCB with partner input, traced and corrected the connections, and reordered. |
| 7 | At 5.0 V with 22 Ω, the scope fit predicted 113.26 mA against 116.0 mA on the bench. The 270 Ω point was below the fit range. | The partners shared the sweep and bench test. Joshua identified two damaged resistors during troubleshooting. |

## Phase 4 — Build the public website from the same content

1. Start with `scripts/build.ps1`, the templates, styles, and existing routes. Make the home page introduce Joshua and feature the board project. Link to the EC EN 340 overview, individual artifacts, and the actual final PDF. Give direct visitors a short system introduction on every artifact, readable figures, a path back to the project, and a next step in the story.
2. Provide a portable static build for a clean Linux checkout. Replace the current Windows/KiCad Python path in the publishing workflow. Build from the committed content, checked figures and measurements, and finished PDF. Keep SPICE regeneration and browser PDF export as documented local authoring steps. Define the verified build command and publish directory (`site/`) in `netlify.toml`. Start with an empty output directory, copy only public assets, and document the clean-clone commands in the README.
3. Serve the built directory over HTTP. Run the updated static and browser checks described in the README. Check keyboard navigation, image descriptions, readable plots and long captions, and the 320, 390 and 1440 px layouts. Check every deep link, download, and PDF from both home and detail views.

**Test and finish.** Build in a fresh checkout from tracked inputs only. Compare the downloadable PDF hash with Phase 3, inventory the publish directory against the public asset list, and verify private reports, review records and course archives are absent. Record exact commands, dependencies, routes exercised, and evidence of the desktop and mobile checks.


### Phase 4 handoff

- Added a Python 3.9+ standard-library site builder, Windows wrapper, Netlify settings, updated validator and clean-clone instructions. The build recreates site/ and copies 16 allowlisted public files, including the final PDF. The overview and artifacts use the shared introduction, ordered artifacts, PCB figures and both feedback records.
- Made a temporary copy from git archive HEAD plus the Phase 4 changed files. Under Ubuntu 22.04 and Python 3.10.12, python3 -B scripts/build-site.py and python3 -B scripts/validate.py passed: seven HTML views, 139 references and 23 exported files. Review records, private reports and course archives were absent. The PDF SHA-256 was 3005a3e20699f3e20df1acd49fa43f8c869467ba2795616019aeed00f12d7248, matching Phase 3.
- Ran scripts/inspect-browser.ps1 on the local temporary copy with Chrome and VS Code Node 24. All seven routes passed at 1440, 390 and 320 px without overflow, broken images, contrast findings or script errors. The skip link and all four details controls passed keyboard checks; reduced motion passed. Visually inspected mobile home and desktop PCB opening screenshots. A first browser attempt raced the build and returned 404s; the sequential rerun passed. Node rejected the UNC path, so use a local copy for browser checks.
- Inspected screenshots of all seven artifact figures at 1440 and 390 px. Plot and schematic labels were small on phones, so each caption now links to the full-size image. Captions remained readable. The local HTTP check fetched all seven pages and 16 public files and compared their bytes; the served PDF matched the Phase 3 hash. Static validation checked all home and detail links. Personal wording and attribution review remains pending. Phase 5 needs the GitHub repository URL and account access.
## Phase 5 — Deploy the tested site from Joshua’s GitHub repository

1. Joshua creates the GitHub repository. Use its supplied URL, check its existing branch/history, and connect the local repository without overwriting remote work. With publishing authorization, push the tested branch and verify the remote commit matches the intended local commit.
2. Import that repository into Joshua’s Netlify account, select the production branch, and use the committed build settings. Record the first successful deploy URL and source commit. Resolve any Linux path, dependency, or filename-case differences in the source and redeploy. [Netlify repository setup](https://docs.netlify.com/start/quickstarts/deploy-from-repository/)
3. Open the Netlify URL signed out. Test the home page, project overview, all artifact deep links on direct navigation and reload, mobile layout, PDF, and evidence downloads. Compare the served PDF hash to the reviewed file.

**Test and finish.** Record the deploy ID, branch, commit, anonymous-access results, and PDF hash. If account access is missing, document the precise remaining account action and leave the phase pending. A custom domain is a separate release step.

## Phase 6 — Connect joshsvenson.com and verify delivery

1. Inspect the current domain destination and record existing web DNS values for rollback. Add the owned apex and www host in Netlify and set `joshsvenson.com` as primary. Apply the site-specific records at the current DNS provider once Joshua authorizes the cutover. Preserve mail and verification records. [Netlify external DNS instructions](https://docs.netlify.com/manage/domains/configure-domains/configure-external-dns/)
2. Check DNS resolution, certificate validity for both names, HTTP-to-HTTPS behavior, and www redirection to the primary domain with a deep path intact. Open the canonical site from a signed-out browser, follow the project story, and download the PDF. Verify its hash and that the deployed revision matches Phase 5.
3. Record the canonical URL, deployment identifier, test date, and PDF filename in the README and final review. Verify each course criterion against the delivered PDF or a working link. Confirm the course portal and accepted format with Joshua. Track submission and receipt independently from website publication.

**Test and finish.** Record observed URLs, status codes, redirect destinations, PDF hash, and any pending course receipt. If DNS or certificate issuance is pending, keep the tested Netlify URL available and repeat the live checks before marking the domain complete.
