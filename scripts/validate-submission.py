"""Verify the exported final PDF, evidence sources, and contents links."""

import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def normalized(text):
    text = re.sub(r"(?<=\w)([-\u2013])[ \t]*\r?\n[ \t]*(?=\w)", r"\1", text)
    return " ".join(text.replace("\u00ad", "").split())


def main():
    metadata = load("content/final-submission.json")
    author = metadata["author"]
    artifacts = {artifact["id"]: artifact for artifact in load("content/artifacts.json")}
    reflection = load("content/reflections.json")
    manifest = load("review/final-content-manifest.json")
    measurements = load("review/final-measurements.json")
    filename = ROOT / "output/pdf" / metadata["pdf"]
    pdf = PdfReader(filename, strict=True)
    pages = [normalized(page.extract_text()) for page in pdf.pages]
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    def contains(page, *values):
        if not 1 <= page <= len(pages):
            check(False, f"Missing PDF page {page}.")
            return
        for value in values:
            check(normalized(value) in pages[page - 1], f"Page {page} missing {value!r}")

    check(len(pages) == manifest["plannedPages"], "PDF pagination differs from the print build.")
    check(manifest["destinations"] == metadata["outline"], "Print manifest has stale contents entries.")
    check([entry["id"] for entry in metadata["outline"]] == metadata["project"]["artifactOrder"] + ["design-journey"],
          "Contents entries are out of project reading order.")
    contains(1, metadata["title"], author["name"], metadata["date"], "Contents",
             author["introduction"], metadata["project"]["title"], metadata["project"]["overview"], metadata["cover"]["caption"])
    for number in range(1, len(pages) + 1):
        contains(number, f"Joshua Svenson / EC EN 340 {number} / {len(pages)}")

    contents_links = []
    external_links = []
    for page_index, page in enumerate(pdf.pages):
        for ref in page.get("/Annots", ()):
            link = ref.get_object()
            if link.get("/Subtype") != "/Link":
                continue
            dest = link.get("/Dest")
            if page_index == 0 and dest:
                contents_links.append(str(dest).lstrip("/"))
            action = link.get("/A", {})
            if action.get("/S") == "/URI":
                external_links.append((page_index + 1, str(action["/URI"])))

    check(contents_links == [entry["id"] for entry in metadata["outline"]],
          "Cover annotations do not match the contents rows in order.")
    definitions = {str(key).lstrip("/"): value for key, value in pdf.named_destinations.items()}
    link_pages = {}
    for entry in metadata["outline"]:
        name, page_number = entry["id"], entry["page"]
        if name in definitions:
            link_pages[name] = pdf.get_destination_page_number(definitions[name]) + 1
        check(link_pages.get(name) == page_number, f"Incorrect PDF destination for {name}.")
        contains(1, f'{entry["title"]} {page_number}')
        if 1 <= page_number <= len(pages):
            # Chromium can omit the space at a line break in an exported heading.
            check("".join(entry["title"].split()) in "".join(pages[page_number - 1].split()),
                  f"Page {page_number} missing heading {entry['title']!r}.")

    check(external_links == [(len(pages), reflection["aimSource"]["url"])],
          "PDF external links differ from the approved BYU reference.")
    check(bool(pdf.trailer["/Root"].get("/StructTreeRoot")), "PDF content is missing structure tags.")

    outline_pages = {entry["id"]: entry["page"] for entry in metadata["outline"]}
    model_page = outline_pages["receiver-simulation"]
    breadboard_page = outline_pages["receiver-breadboard"]
    pcb_page = outline_pages["receiver-pcb"]
    pcb_retest_page = pcb_page + 2
    led_page = outline_pages["led-characterization"]
    journey_page = outline_pages["design-journey"]
    for artifact_id, artifact in artifacts.items():
        page = outline_pages[artifact_id]
        check(next(entry["title"] for entry in metadata["outline"] if entry["id"] == artifact_id) == artifact["title"],
              f"Contents title differs from the artifact title for {artifact_id}.")
        contains(page, artifact["problem"], artifact["contribution"])
        if artifact_id != "receiver-pcb":
            contains(page, artifact["media"]["caption"], artifact["result"])
            if 1 <= page <= len(pages):
                positions = [pages[page - 1].find(normalized(value)) for value in
                             (artifact["problem"], artifact["contribution"], artifact["media"]["caption"], artifact["result"])]
                check(positions == sorted(set(positions)) and positions[0] >= 0,
                      f"Question, contribution, figure, and result are out of order for {artifact_id}.")

    for artifact_id, page in (("receiver-simulation", model_page), ("receiver-breadboard", breadboard_page),
                              ("receiver-pcb", pcb_retest_page), ("led-characterization", led_page)):
        contains(page, artifacts[artifact_id]["demonstrates"])
    contains(led_page, "10.81 mA with 270 Ω", "ln(I / 0.1 A)")

    spice = measurements["simulation"]
    contains(model_page, f'{-spice["notch_db_at_20000_hz"]:.1f} dB',
             f'{spice["modeled_passband_spread_db"]:.2f} dB',
             f'{spice["transient_vpp_rel_vgnd"]:.2f} V peak-to-peak')
    for page, dataset, export in ((breadboard_page, "breadboard_receiver", "scope_20.csv"),
                                  (pcb_retest_page, "pcb_receiver", "r26.csv")):
        values = measurements[dataset]["rectangular"]
        contains(page, export, f'{values["tone_spread_db"]:.2f} dB',
                 f'{values["margin_v"] * 1000:.0f} mV',
                 *(f"{v * 1000:.0f}" for v in values["tone_v_rms"]),
                 f'{values["largest_other_hz"]:,.1f} Hz')
    peak = measurements["breadboard_receiver"]["window_0_to_5_ms"]["max_v"]
    contains(breadboard_page, f"{peak:.2f} V", "transmitter capture")
    pcb = artifacts["receiver-pcb"]
    contains(pcb_page, "U1 pins 3 and 5", "/vgnd", "pin 4 stayed on GND", pcb["secondaryMedia"][0]["caption"])
    contains(pcb_page + 1, "Rerouting the mid-supply reference", "JLCPCB",
             pcb["media"]["caption"], pcb["secondaryMedia"][1]["caption"])
    contains(pcb_retest_page, "Testing the replacement receiver", "trans23.csv", "3.3 V, GND, RX, TX",
             pcb["secondaryMedia"][2]["caption"], pcb["result"])
    for row in measurements["led"]["bench_comparison"]:
        contains(led_page, f'{row["ohms"]} Ω', f'{row["predicted_a"] * 1000:.2f}',
                 f'{row["measured_a"] * 1000:.1f}', f'{row["relative_error"] * 100:+.1f}%')
    contains(led_page, "scope_0.csv", "sense resistor", "an extrapolation below it")
    contains(journey_page, *(aim["name"] for aim in reflection["aims"]), reflection["ai"]["disclosure"])
    for key in ("revision", "authorReview"):
        feedback = reflection[key]
        contains(journey_page, feedback["heading"], feedback["source"], feedback["paragraph"])

    for name, source in measurements["sources"].items():
        raw = (ROOT / source["path"]).read_bytes()
        check(hashlib.sha256(raw).hexdigest() == source["sha256"], f"Measurement source changed: {name}.")
    for name in ("class_order", "replacement"):
        nets = measurements["pcb_nets"][name]
        expected = "GND" if name == "class_order" else "/vgnd"
        check(all(nets[pad] == expected for pad in ("U1.3", "U1.5", "C5.1", "C13.1", "R8.2"))
              and nets["U1.4"] == "GND", f"Unexpected ground assignments on {name}.")
    check(not re.search(r"Check[pP]oint 2|file:///|/mnt/j/|[A-Z]:\\Documents", " ".join(pages)),
          "A stale checkpoint heading or private file path appears in the final PDF.")
    digest = hashlib.sha256(filename.read_bytes()).hexdigest()
    report = {"passed": not errors, "pdf": filename.relative_to(ROOT).as_posix(),
              "pages": len(pages), "sha256": digest, "bytes": filename.stat().st_size,
              "contentsDestinations": link_pages, "externalLinks": external_links,
              "measurementsTraced": list(measurements["sources"]), "errors": errors}
    (ROOT / "review/final-pdf-validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
