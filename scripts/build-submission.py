"""Build the final PDF reading view from the portfolio and checked measurements."""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def escape(value):
    return html.escape(str(value), quote=True)


def p(text, class_name=""):
    css = f' class="{class_name}"' if class_name else ""
    return f"<p{css}>{escape(text)}</p>"


def figure(media, class_name=""):
    return (
        f'<figure class="{class_name}">'
        f'<img src="{escape(media["src"])}" alt="{escape(media["alt"])}">'
        f'<figcaption>{escape(media["caption"])}</figcaption></figure>'
    )


def table(headers, rows, label):
    head = "".join(f'<th scope="col">{escape(value)}</th>' for value in headers)
    body = []
    for row in rows:
        cells = f'<th scope="row">{escape(row[0])}</th>'
        cells += "".join(f"<td>{escape(value)}</td>" for value in row[1:])
        body.append(f"<tr>{cells}</tr>")
    return f'<table aria-label="{escape(label)}"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def section(entry, eyebrow, body):
    return (
        f'<section class="submission-page" id="{escape(entry["id"])}">'
        f'{p(eyebrow, "submission-kicker")}<h2>{escape(entry["title"])}</h2>{body}</section>'
    )


def spectrum_table(data, dataset_label):
    values = data["rectangular"]
    rows = list(zip(("1,250 Hz", "2,000 Hz", "3,636 Hz"),
                    (f"{hz:,.1f} Hz" for hz in values["bin_hz"]),
                    (f"{v * 1000:.0f}" for v in values["tone_v_rms"])))
    rows.append(("Largest other bin", f'{values["largest_other_hz"]:,.1f} Hz',
                 f'{values["largest_other_v_rms"] * 1000:.0f}'))
    return table(("Peak", "FFT bin", "Amplitude (mV RMS)"), rows, dataset_label)


def fft_method(data, source):
    start, end = data["range_s"]
    return p(
        f"{source}, CH1. {data['samples']:,} samples at 100 kS/s, {start * 1000:.2f} to {end * 1000:+.2f} ms."
        " Mean removed, rectangular FFT, one-sided RMS (√2 × |FFT| / N for non-edge bins)."
        " Peak search above DC through 50 kHz. Other bins exclude ±100 Hz around each player tone and include harmonics.",
        "method",
    )


def cover(metadata, outline):
    author = metadata["author"]
    contents = "".join(
        f'<a class="contents-row" href="#{escape(row["id"])}"><span>{escape(row["title"])}</span>'
        f'<span class="contents-page">{row["page"]}</span></a>' for row in outline
    )
    return (
        '<section class="submission-page submission-cover" id="cover">'
        + p(f'EC EN 340  /  {metadata["term"]}', "submission-kicker")
        + f'<h1>{escape(metadata["title"])}</h1>'
        + p(author["name"], "submission-owner")
        + p(f'{author["program"]} · {author["school"]} · {author["graduation"]}', "submission-education")
        + p(author["introduction"], "cover-intro")
        + f'<h2 class="cover-project">{escape(metadata["project"]["title"])}</h2>'
        + p(metadata["project"]["overview"])
        + figure(metadata["cover"], "cover-photo")
        + '<nav class="submission-contents" aria-label="Table of contents"><h2>Contents</h2>'
        + contents
        + "</nav>"
        + p(metadata["date"], "cover-date")
        + "</section>"
    )


def simulation(entry, artifact):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["problem"]), p(artifact["contribution"]), p(artifact["approach"][0]),
        figure(artifact["media"]), p(artifact["result"]), p(artifact["learning"]),
        p(artifact["limitations"][0], "method"),
        p(artifact["verification"], "method"),
        p(artifact["demonstrates"]),
        p("Sources · Lab03.sch and the archived Lab 3 Milestone 1 netlist.cir.", "sources"),
    )))


def breadboard(entry, artifact, data):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["problem"]), p(artifact["contribution"]),
        figure(artifact["media"]), p(artifact["result"]),
        spectrum_table(data, "Breadboard receiver spectral peaks"),
        p("The largest bin outside the player-tone bands was 135 mV RMS near 6 kHz, 214 mV below the weakest player peak."),
        p(artifact["learning"]),
        p("The saved trace leaves the probe point, optical setup, scope range, and bandwidth unconfirmed. "
          "Capturing the input, stages, bias, and supply at several drive levels could locate the flattening. "
          "A fixed-input sweep and source-off capture would establish gain variation and the noise floor.", "method"),
        fft_method(data, "scope_20.csv"),
        p(artifact["demonstrates"]),
        p("Sources · scope_20.csv and Lab 3 report, pp. 7–10. The checkpoint’s scope_17.csv is a transmitter capture.", "sources"),
    )))


def pcb_story(entry, artifact):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["problem"]), p(artifact["contribution"]), p(artifact["approach"][0]),
        figure(artifact["secondaryMedia"][0], "schematic"),
        p(artifact["verification"], "method"),
        p("Sources · Class-order and replacement KiCad revisions and the marked schematic.", "sources"),
    )))


def pcb_layout(artifact):
    entry = {"id": "pcb-layout", "title": "Rerouting the mid-supply reference"}
    return section(entry, "Receiver board diagnosis · continued", "".join((
        p(artifact["approach"][1]),
        '<div class="board-details">', figure(artifact["secondaryMedia"][1], "routing"),
        figure(artifact["media"], "detail-photo"), "</div>",
        p("The retest checked whether the corrected receiver could recover the player tones."),
        p("Sources · Replacement KiCad revision, routing markup, and assembled board photo.", "sources"),
    )))


def pcb_test(artifact, data, transmitters):
    entry = {"id": "pcb-test", "title": "Testing the replacement receiver"}
    tx = transmitters["pcb_transmitter"]
    return section(entry, "Receiver board diagnosis · continued", "".join((
        p("My lab partner and I soldered and tested the replacement together. We looked for peaks at the three "
          "player-tone frequencies to see whether the receiver could recover them after the reroute."),
        figure(artifact["secondaryMedia"][2]), p(artifact["result"]),
        spectrum_table(data, "Replacement receiver spectral peaks"),
        p(artifact["limitations"][0], "method"), p(artifact["limitations"][1]),
        p(artifact["learning"]), fft_method(data, "r26.csv"),
        p(artifact["demonstrates"]),
        p(f"Transmitter check · The separate trans23.csv CH2 trace has a dominant bin at {tx['dominant_bin_hz']/1000:.2f} kHz. "
          "The transmitter probe node was unconfirmed.", "sources"),
    )))


def led_circuit():
    return """<figure class="led-circuit">
<svg viewBox="0 0 178 210" role="img" aria-label="6 volt rail through high-side PMOS, LED, and 10 ohm sense resistor to ground. CH2 probes the LED anode, and CH1 probes the cathode.">
<g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round">
<path d="M49 23v10m0 24v35m0 25v34m0 24v12m-10 0h20m-16 4h12m-9 4h6"/>
<rect x="19" y="33" width="60" height="24"/><path d="M19 45H4"/>
<path d="M39 92h20l-10 17z M39 112h20 M63 105l11-10m-4 0h4v4m-7 10l11-10m-4 0h4v4M49 109v8"/>
<rect x="40" y="151" width="18" height="24"/>
<path d="M49 76h34m-34 58h34"/>
</g>
<g fill="currentColor">
<circle cx="49" cy="76" r="2.6"/><circle cx="49" cy="134" r="2.6"/>
<text x="49" y="17" text-anchor="middle">6 V supply</text><text x="49" y="49" text-anchor="middle">PMOS</text>
<text x="88" y="80">CH2 · anode</text><text x="65" y="121">LED</text>
<text x="88" y="138">CH1 · cathode</text><text x="66" y="166">10 Ω sense</text><text x="65" y="192">Common ground</text>
</g></svg>
<figcaption>Bench sweep. A function-generator ramp drives the PMOS gate.</figcaption>
</figure>"""


def led_page(entry, artifact, data):
    bench_rows = []
    for point in data["bench_comparison"]:
        bench_rows.append((f'{point["ohms"]} Ω', f'{point["predicted_a"] * 1000:.2f}',
                           f'{point["measured_a"] * 1000:.1f}', f'{point["relative_error"] * 100:+.1f}%'))
    term, log_term, series = data["fit_coefficients"]
    return section(entry, artifact["milestone"], "".join((
        p(artifact["problem"]), p(artifact["contribution"]),
        p("A high-side PMOS swept the LED current. Ground-referenced CH2 read the anode and CH1 read the cathode. "
          "I subtracted the quiet CH1 baseline, then divided corrected CH1 by the nominal 10 Ω sense resistance "
          "for current and subtracted corrected CH1 from CH2 for LED voltage. The fit uses 20 ms averages."),
        '<div class="led-figures">', figure(artifact["media"]), led_circuit(), "</div>",
        p(artifact["result"]),
        table(("5.0 V load", "Fit (mA)", "DMM (mA)", "Error vs. DMM"), bench_rows, "LED model comparison"),
        p(f"Scope fit with I in amperes · VLED = {term:.3f} + {log_term:.4f} ln(I / 0.1 A) + {series:.2f} I. "
          "I used the CH1 mean from −1.137 to −1.000 s and −0.200 to +0.150 s. I averaged the forward ramp "
          "from −0.800 to −0.280 s in 20 ms blocks. The export’s F1 disagrees with raw CH2 minus CH1.",
          "method"),
        p(artifact["learning"]),
        p("The fit and baseline exclude the DMM readings. The original bench calibration sequence is unknown.", "method"),
        p(artifact["demonstrates"]),
        p("Sources · scope_0.csv, Qucs-S sense circuit, and Lab 4 report, pp. 2–3 and 8.", "sources"),
    )))


def journey(entry, reflection):
    body = [p(text) for text in reflection["paragraphs"]]
    for aim in reflection["aims"]:
        body.extend((f'<h3>{escape(aim["name"])}</h3>', p(aim["paragraph"])))
    for key in ("revision", "authorReview"):
        feedback = reflection[key]
        body.extend((f'<h3>{escape(feedback["heading"])}</h3>', p(feedback["source"], "feedback-source"),
                     p(feedback["paragraph"])))
    body.extend((
        "<h3>Next step</h3>", p(reflection["nextStep"]),
        '<div class="submission-ai"><h3>AI disclosure</h3>',
        p(reflection["ai"]["disclosure"], "required-ai"), "</div>",
        f'<p class="sources"><a href="{escape(reflection["aimSource"]["url"])}">'
        f'{escape(reflection["aimSource"]["title"])}</a></p>',
    ))
    return section(entry, "EC EN 340  /  Reflection", "".join(body))


def main():
    data = read_json("review/final-measurements.json")
    metadata = read_json("content/final-submission.json")
    reflection = read_json("content/reflections.json")
    artifacts = {artifact["id"]: artifact for artifact in read_json("content/artifacts.json")}
    order = metadata["project"]["artifactOrder"]
    outline = metadata["outline"]
    entries = {entry["id"]: entry for entry in outline}
    model, bread, pcb, led = (artifacts[artifact_id] for artifact_id in order)
    pages = (
        cover(metadata, outline),
        simulation(entries[model["id"]], model),
        breadboard(entries[bread["id"]], bread, data["breadboard_receiver"]),
        pcb_story(entries[pcb["id"]], pcb),
        pcb_layout(pcb),
        pcb_test(pcb, data["pcb_receiver"], data["transmitters"]),
        led_page(entries[led["id"]], led, data["led"]),
        journey(entries["design-journey"], reflection),
    )
    template = (ROOT / "templates/submission.html").read_text(encoding="utf-8")
    html_text = template.replace("{{DOCUMENT_TITLE}}", escape(f'{metadata["title"]} | {metadata["author"]["name"]}'))
    html_text = html_text.replace("{{PAGES}}", "\n".join(pages))
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/review.html").write_text(html_text, encoding="utf-8")
    manifest = {"contentDate": metadata["dateISO"], "pdf": metadata["pdf"], "destinations": outline,
                "aims": [aim["name"] for aim in reflection["aims"]], "plannedPages": len(pages)}
    (ROOT / "review/final-content-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built review.html with {len(pages)} planned portfolio pages.")


if __name__ == "__main__":
    main()

