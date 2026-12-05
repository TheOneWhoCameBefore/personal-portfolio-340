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
        " Mean removed. Rectangular, one-sided RMS spectrum (√2 × |FFT| / N for non-edge bins)."
        " Peak search from above DC through 50 kHz. The other-peak search excludes ±100 Hz"
        " around 1,250, 2,000, and 3,636 Hz but includes harmonics.",
        "method",
    )


def cover(profile, metadata, outline):
    contents = "".join(
        f'<a class="contents-row" href="#{escape(row["id"])}"><span>{escape(row["title"])}</span>'
        f'<span class="contents-page">{row["page"]}</span></a>' for row in outline
    )
    return (
        '<section class="submission-page submission-cover" id="cover">'
        + p(f'EC EN 340  /  {metadata["term"]}', "submission-kicker")
        + f'<h1>{escape(metadata["title"])}</h1>'
        + p(profile["name"], "submission-owner")
        + p(f'{profile["program"]} · {profile["school"]} · {profile["graduation"]}', "submission-education")
        + p(profile["introduction"], "cover-intro")
        + figure(metadata["cover"], "cover-photo")
        + '<nav class="submission-contents" aria-label="Table of contents"><h2>Contents</h2>'
        + contents
        + "</nav>"
        + p(metadata["date"], "cover-date")
        + "</section>"
    )


def simulation(entry, artifact):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["result"], "lead"), figure(artifact["media"]), p(artifact["contribution"]),
        p(artifact["problem"]), p(artifact["approach"][0]), p(artifact["learning"]),
        p(artifact["approach"][1] + " " + artifact["limitations"][0], "method"),
        p(artifact["verification"], "method"),
        p("Sources · Lab03.sch and the archived Lab 3 Milestone 1 netlist.cir.", "sources"),
    )))


def breadboard(entry, artifact, data):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["result"], "lead"), figure(artifact["media"]),
        p(artifact["problem"] + " " + artifact["contribution"]),
        spectrum_table(data, "Breadboard receiver spectral peaks"),
        p("The 6 kHz component leaves 214 mV between the smallest player peak and the largest remaining bin. "
          "I can compare those peaks within this capture. A controlled sweep would be needed to measure gain flatness."),
        p("I initially read the 3.45 V axis limit as a measured peak. The CSV put it at 3.16 V in this window, "
          "with an upper plateau near 3.14 V. Locating its cause would take simultaneous stimulus, stage, and rail captures. "
          "The separate F1 spectrum repeats at 397 mV."),
        fft_method(data, "scope_20.csv"),
        p("Sources · scope_20.csv and Lab 3 report, pp. 7–10. The export is the breadboard receiver. "
          "Its probe point, distance, scope range, and analog bandwidth are unconfirmed. "
          "The checkpoint’s scope_17.csv is a transmitter capture.", "sources"),
    )))


def pcb_story(entry, artifact):
    return section(entry, artifact["milestone"], "".join((
        p(artifact["summary"], "lead"),
        '<div class="story-intro"><div>', p(artifact["problem"]), p("I corrected the schematic and routing that evening."),
        "</div>", figure(artifact["media"], "detail-photo"), "</div>",
        '<div class="markup">', figure(artifact["secondaryMedia"][0], "schematic"),
        figure(artifact["secondaryMedia"][1], "routing"), "</div>",
        p(artifact["approach"][0]), p(artifact["approach"][1]),
        p("The replacement arrived one day before the deadline. My lab partner and I soldered it and saw peaks "
          "at the intended frequencies on the retest."),
        p("Sources · Class-order and replacement KiCad revisions, board photos, and the routing markup.", "sources"),
    )))


def pcb_test(entry, artifact, data, transmitters):
    values = data["rectangular"]
    tx = transmitters["pcb_transmitter"]
    margin = values["margin_v"] * 1000
    spread = values["tone_spread_db"]
    hann = data["hann"]["tone_spread_db"]
    return section(entry, "Lab 3, Replacement board", "".join((
        p("The replacement receiver showed three player tones. The smallest was 355 mV RMS. "
          f"It stood {margin:.0f} mV above the largest bin outside the three tone bands.", "lead"),
        figure(artifact["secondaryMedia"][2]),
        spectrum_table(data, "Replacement receiver spectral peaks"),
        p(f"The three-tone spread is {spread:.2f} dB with a rectangular window and {hann:.2f} dB with a Hann window. "
          "These are whole-record bin amplitudes from a burst capture. A controlled input sweep and a source-off "
          "record would establish gain variation and the noise floor."),
        p(artifact["limitations"][0]),
        fft_method(data, "r26.csv"),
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
    sample = data["raw_check"]
    term, log_term, series = data["fit_coefficients"]
    return section(entry, artifact["milestone"], "".join((
        p(artifact["result"], "lead"),
        '<div class="led-figures">', figure(artifact["media"]), led_circuit(), "</div>",
        p(artifact["problem"] + " " + artifact["contribution"]),
        table(("5.0 V load", "Fit (mA)", "DMM (mA)", "Error vs. DMM"), bench_rows, "LED model comparison"),
        p(f"At −0.630 s the raw channels read {sample['ch1_v']:.5f} V and {sample['ch2_v']:.5f} V. "
          f"With a CH1 baseline of {data['ch1_baseline_v']:.4f} V and a nominal 10 Ω, the sample gives "
          f"{sample['current_a'] * 1000:.2f} mA and {sample['led_v']:.3f} V across the LED."),
        p(f"Scope fit with I in amperes · VLED = {term:.3f} + {log_term:.4f} ln(I / 0.1 A) + {series:.2f} I. "
          "I used the CH1 mean from −1.137 to −1.000 s and −0.200 to +0.150 s. I averaged the forward ramp "
          "from −0.800 to −0.280 s in 20 ms blocks. The export’s F1 disagrees with raw CH2 minus CH1.",
          "method"),
        p("The 270 Ω prediction is below the fitted current range. The new fit uses only the scope sweep. "
          "The original bench-calibration sequence and the measured value of the sense resistor are unknown. "
          "A separate zero check and a measured sense resistance would improve the next sweep.", "method"),
        p("Sources · scope_0.csv, Qucs-S sense circuit, and Lab 4 report, pp. 2–3 and 8.", "sources"),
    )))


def journey(entry, reflection):
    body = [p(text) for text in reflection["paragraphs"]]
    for aim in reflection["aims"]:
        body.extend((f'<h3>{escape(aim["name"])}</h3>', p(aim["paragraph"])))
    body.extend((
        f'<h3>{escape(reflection["revision"]["heading"])}</h3>',
        p(reflection["revision"]["paragraph"]),
        "<h3>Next step</h3>", p(reflection["nextStep"]),
        '<div class="submission-ai"><h3>AI disclosure</h3>',
        p(reflection["ai"]["disclosure"], "required-ai"), "</div>",
        f'<p class="sources"><a href="{escape(reflection["aimSource"]["url"])}">'
        f'{escape(reflection["aimSource"]["title"])}</a></p>',
    ))
    return section(entry, "EC EN 340  /  Reflection", "".join(body))


def main():
    profile = read_json("content/profile.json")
    data = read_json("review/final-measurements.json")
    metadata = read_json("content/final-submission.json")
    reflection = read_json("content/reflections.json")
    model, bread, pcb, led = read_json("content/artifacts.json")
    outline = metadata["outline"]
    pages = (
        cover(profile, metadata, outline),
        simulation(outline[0], model),
        breadboard(outline[1], bread, data["breadboard_receiver"]),
        pcb_story(outline[2], pcb),
        pcb_test(outline[3], pcb, data["pcb_receiver"], data["transmitters"]),
        led_page(outline[4], led, data["led"]),
        journey(outline[5], reflection),
    )
    template = (ROOT / "templates/submission.html").read_text(encoding="utf-8")
    html_text = template.replace("{{PAGES}}", "\n".join(pages))
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/review.html").write_text(html_text, encoding="utf-8")
    manifest = {"contentDate": metadata["dateISO"], "pdf": metadata["pdf"], "destinations": outline,
                "aims": [aim["name"] for aim in reflection["aims"]], "plannedPages": len(pages)}
    (ROOT / "review/final-content-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built review.html with {len(pages)} planned portfolio pages.")


if __name__ == "__main__":
    main()

