"""Regenerate the final portfolio plots and record their measurements from original files."""

import csv
import ctypes as ct
import hashlib
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
from reportlab.lib.colors import HexColor

from prepare_evidence import child, children, sexpr

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "Resources/google drive export"
EVIDENCE = ROOT / "assets/evidence"
FINAL = EVIDENCE / "final"
FIGURES = EVIDENCE / "portfolio"
ORIGINAL_BOARD = LABS / "Lab 3 Milestone 3/receiver_pcb/receiver_pcb.kicad_pcb"
NETLIST = LABS / "Lab 3 Milestone 1/netlist.cir"
INK = HexColor("#18292b")
TEAL = HexColor("#17635e")
RUST = HexColor("#a03929")
GRID = HexColor("#dbe2de")
DOTS = HexColor("#a5b9b7")
PAPER = HexColor("#ffffff")
TONES = (1250, 2000, 3636)


def capture(path, units):
    """Read the matching scope block, ignoring empty instrument padding."""
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.reader(stream)
        for row in rows:
            if row and row[0] == units:
                break
        else:
            raise ValueError(f"No {units} block in {path.name}")
        data = []
        for row in rows:
            if not row or not any(row):
                break
            if row[0] == "x-axis":
                break
            if all(row):
                data.append([float(field) for field in row])
    data = np.asarray(data)
    if data.ndim != 2 or len(data) < 2:
        raise ValueError(f"No usable samples in {path.name}")
    return data.T


def fft(t, v, window):
    step = float(np.median(np.diff(t)))
    if not np.allclose(np.diff(t), step, rtol=1e-6, atol=1e-12):
        raise ValueError("Time samples must form an uninterrupted uniform series.")
    weights = np.hanning(len(v)) if window == "hann" else np.ones_like(v)
    f = np.fft.rfftfreq(len(v), step)
    rms = np.sqrt(2) * np.abs(np.fft.rfft(weights * (v - v.mean()))) / weights.sum()
    rms[0] /= np.sqrt(2)
    if len(v) % 2 == 0:
        rms[-1] /= np.sqrt(2)
    return f, rms


def receiver(path):
    t, v = capture(path, "second")
    ff, displayed = capture(path, "Hertz")
    stats = {"samples": len(t), "range_s": t[[0, -1]].tolist(), "mean_v": float(v.mean()),
             "display_fft": {"end_hz": float(ff[-1]), "max_v": float(displayed.max()),
                             "bins_at_max": int(np.sum(displayed == displayed.max()))}}
    window = (t >= 0) & (t <= .005)
    zoom = t[window] * 1000, v[window]
    stats["window_0_to_5_ms"] = {"min_v": float(zoom[1].min()), "max_v": float(zoom[1].max())}
    for method in ("rectangular", "hann"):
        f, rms = fft(t, v, method)
        signal_bands = np.abs(f[:, None] - TONES) <= 100
        tone_indices = np.argmax(np.where(signal_bands, rms[:, None], -1), axis=0)
        tone_amplitude = rms[tone_indices]
        rest_idx = int(np.argmax(np.where((f > 0) & ~signal_bands.any(axis=1), rms, -1)))
        stats[method] = {
            "bin_hz": f[tone_indices].tolist(),
            "tone_v_rms": tone_amplitude.tolist(),
            "largest_other_hz": float(f[rest_idx]),
            "largest_other_v_rms": float(rms[rest_idx]),
            "margin_v": float(tone_amplitude.min() - rms[rest_idx]),
            "tone_spread_db": float(20 * np.log10(tone_amplitude.max() / tone_amplitude.min())),
        }
    return stats, zoom, (f, rms)


def led_fit(path):
    t, ch1, ch2, f1 = capture(path, "second")
    quiet = ((t >= -1.137) & (t <= -1.0)) | ((t >= -.20) & (t <= .15))
    baseline = float(ch1[quiet].mean())
    corrected = ch1 - baseline
    current = corrected / 10
    voltage = ch2 - corrected
    ramp = (t >= -.800) & (t < -.280)
    current_bins = current[ramp].reshape(-1, 20).mean(axis=1)
    voltage_bins = voltage[ramp].reshape(-1, 20).mean(axis=1)

    def basis(i):
        return np.column_stack((np.ones_like(i), np.log(i / .1), i))

    coeff, *_ = np.linalg.lstsq(basis(current_bins), voltage_bins, rcond=None)
    predictions = []
    for load, measured in ((270, .011), (22, .116)):
        low, high = 1e-6, 5 / load
        for _ in range(50):
            i = (low + high) / 2
            if (basis(np.array([i])) @ coeff)[0] + i * load < 5:
                low = i
            else:
                high = i
        predictions.append({"ohms": load, "measured_a": measured, "predicted_a": i,
                            "relative_error": (i - measured) / measured,
                            "calculated_dmm_diode_v": 5 - measured * load})
    sample = int(np.argmin(np.abs(t - (-.630))))
    stats = {"samples": len(t), "sample_hz": float(1 / np.median(np.diff(t))),
             "ch1_baseline_v": baseline, "off_samples": int(quiet.sum()),
             "fit_interval_s": [-.800, -.280], "bin_samples": 20,
             "fit_current_a": [float(current_bins.min()), float(current_bins.max())],
             "fit_coefficients": coeff.tolist(),
             "fit_voltage_rmse": float(np.sqrt(np.mean((basis(current_bins) @ coeff - voltage_bins) ** 2))),
             "calculated_model": {"n_at_26mv": float(coeff[1] / .026),
                                  "is_a": float(.1 * np.exp(-coeff[0] / coeff[1])),
                                  "rs_ohms": float(coeff[2])},
             "max_f1_difference_v": float(np.max(np.abs(f1 - (ch2 - ch1)))),
             "raw_check": {"t_s": float(t[sample]), "ch1_v": float(ch1[sample]),
                           "ch2_v": float(ch2[sample]), "led_v": float(voltage[sample]),
                           "current_a": float(current[sample])},
             "bench_comparison": predictions}
    i = np.linspace(current_bins.min(), current_bins.max(), 250)
    return stats, (voltage[ramp], current[ramp]), (voltage_bins, current_bins), (basis(i) @ coeff, i)


class SpiceVector(ct.Structure):
    _fields_ = [("name", ct.c_char_p), ("kind", ct.c_int), ("flags", ct.c_short),
                ("real", ct.POINTER(ct.c_double)), ("imaginary", ct.c_void_p),
                ("length", ct.c_int)]


def simulate(kicad, vendor_model):
    """Run the transient deck and a fixed-current AC sweep using KiCad's ngspice DLL."""
    bin_path = kicad / "bin"
    messages = []
    message_type = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    exit_type = ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)

    @message_type
    def receive(message, *_):
        messages.append(message.decode(errors="replace"))
        return 0

    no_status = message_type(lambda *_: 0)
    no_exit = exit_type(lambda *_: 0)

    with os.add_dll_directory(str(bin_path)):
        lib = ct.CDLL(str(bin_path / "ngspice.dll"))
        lib.ngSpice_Init.argtypes = [message_type, message_type, exit_type,
                                   ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.c_void_p]
        lib.ngSpice_Command.argtypes = [ct.c_char_p]
        lib.ngSpice_Circ.argtypes = [ct.POINTER(ct.c_char_p)]
        lib.ngGet_Vec_Info.argtypes = [ct.c_char_p]
        lib.ngGet_Vec_Info.restype = ct.POINTER(SpiceVector)
        lib.ngSpice_Init(receive, no_status, no_exit, None, None, None, None)

        def require_success():
            errors = [line for line in messages if "error" in line.lower()]
            if errors:
                raise RuntimeError("\n".join(errors))

        def command(line):
            messages.clear()
            if lib.ngSpice_Command(line.encode("ascii")):
                raise RuntimeError(f"ngspice command failed: {line}")
            require_success()

        for name in ("spice2poly.cm", "analog.cm"):
            module = kicad / "lib/ngspice" / name
            short = ct.create_unicode_buffer(1024)
            if not ct.windll.kernel32.GetShortPathNameW(str(module), short, len(short)):
                raise FileNotFoundError(module)
            command(f"codemodel {Path(short.value).as_posix()}")

        # Qucs's maths include is used by its control environment. This build reads vectors directly.
        raw = NETLIST.read_text(encoding="utf-8-sig").split(".control")[0]
        circuit = ["* EC EN 340 receiver from the archived Qucs-S netlist"]
        circuit.extend(line for line in raw.splitlines()[1:]
                       if line.strip() and not line.upper().startswith(".INCLUDE"))
        model = vendor_model.read_text(encoding="ascii").splitlines()

        def load_deck(lines):
            messages.clear()
            encoded = [line.encode("ascii") for line in [*lines, *model, ".end"]]
            args = (ct.c_char_p * (len(encoded) + 1))(*encoded, None)
            if lib.ngSpice_Circ(args):
                raise RuntimeError("ngspice could not load the receiver circuit.")
            require_success()

        def vector(name):
            pointer = lib.ngGet_Vec_Info(name.encode("ascii"))
            if not pointer or not pointer.contents.real or not pointer.contents.length:
                raise RuntimeError(f"No real ngspice vector for {name}")
            result = pointer.contents
            return np.ctypeslib.as_array(result.real, shape=(result.length,)).copy()

        load_deck(circuit)
        command("save v(in) v(s1_out) v(notch_out) v(out) v(vn) v(vp)")
        command("tran 2.08333e-08 0.005 0")
        transient = vector("out")
        transient_vpp = float(np.ptp(transient))

        # Only Is excites the AC sweep. The original DC ambient bias is retained.
        ac = []
        for line in circuit:
            source = line.split()[0]
            if source in {"V1", "In2", "In3"}:
                line = line.rsplit(" AC ", 1)[0] + " AC 0"
            ac.append(line)

        def sweep(sweep_command):
            load_deck(ac)
            command("save v(in) v(s1_out) v(notch_out) v(out)")
            command(sweep_command)
            command("let notch_db = db(v(notch_out)/v(s1_out))")
            command("let output_db = db(v(out)/40n)")
            command("let voltage_db = db(v(out)/v(in))")
            command("let freq_hz = real(frequency)")
            return tuple(vector(x) for x in ("freq_hz", "notch_db", "output_db", "voltage_db"))

        _, at_notch, _, _ = sweep("ac lin 1 20000 20000")
        _, _, band, _ = sweep("ac lin 2387 1250 3636")
        sweep_data = sweep("ac lin 3001 1000 31000")
    stats = {"ngspice": "45.2 (KiCad 9)", "ac_input_a": 40e-9,
             "notch_db_at_20000_hz": float(at_notch[0]), "passband_hz": [1250, 3636],
             "modeled_passband_spread_db": float(np.ptp(band)),
             "modeled_transimpedance_db_ohm": [float(band.min()), float(band.max())],
             "transient_duration_s": .005, "transient_vpp_rel_vgnd": transient_vpp,
             "vendor_sha256": hashlib.sha256(vendor_model.read_bytes()).hexdigest()}
    return stats, sweep_data


def verify_pcb_pads(path):
    positions = {"U1": ("3", "4", "5"), "R8": ("2",), "C5": ("1",), "C13": ("1",),
                 "J3": ("1", "2", "3", "4"), "J8": ("1",), "R1": ("1", "2"), "J1": ("8",)}
    board = sexpr(path.read_text(encoding="utf-8-sig"))
    nets = {}
    for footprint in children(board, "footprint"):
        props = {prop[1]: prop[2] for prop in children(footprint, "property")}
        ref = props.get("Reference")
        if ref in positions:
            for pad in children(footprint, "pad"):
                if pad[1] in positions[ref]:
                    nets[f"{ref}.{pad[1]}"] = child(pad, "net")[1]
    if len(nets) != sum(map(len, positions.values())):
        raise ValueError(f"An expected pad was missing from {path}.")
    return nets


def label(drawing, x, y, text, *, size=16, color=INK, anchor="start"):
    drawing.add(String(x, y, text, fontName="Helvetica", fontSize=size,
                       fillColor=color, textAnchor=anchor))


def chart(x_range, y_range, xticks, yticks, x_label, y_label, height=325):
    drawing = Drawing(680, height)
    left, right, bottom, top = 62, 660, 59, height - 38

    def x_position(x):
        return left + (right - left) * (x - x_range[0]) / (x_range[1] - x_range[0])

    def y_position(y):
        return bottom + (top - bottom) * (y - y_range[0]) / (y_range[1] - y_range[0])

    drawing.add(Rect(0, 0, 680, height, strokeColor=None, fillColor=PAPER))
    for y in yticks:
        pos = y_position(y)
        drawing.add(Line(left, pos, right, pos, strokeColor=GRID, strokeWidth=.8))
        label(drawing, left - 10, pos - 5, f"{y:g}", size=15, anchor="end")
    for x in xticks:
        pos = x_position(x)
        drawing.add(Line(pos, bottom, pos, top, strokeColor=GRID, strokeWidth=.8))
        label(drawing, pos, bottom - 23, f"{x:g}", size=15, anchor="middle")
    drawing.add(Line(left, bottom, right, bottom, strokeColor=INK, strokeWidth=.9))
    drawing.add(Line(left, bottom, left, top, strokeColor=INK, strokeWidth=.9))
    label(drawing, left, top + 17, y_label)
    label(drawing, (left + right) / 2, 12, x_label, anchor="middle")
    return drawing, x_position, y_position


def trace(drawing, x, y, x_position, y_position, *, color=TEAL, width=2):
    drawing.add(PolyLine(list(zip(x_position(x), y_position(y))), fillColor=None,
                         strokeColor=color, strokeWidth=width))


def figures(bread_zoom, pcb_fft, spice, led):
    model, (f, db, _, _) = spice
    drawing, x, y = chart((1, 30), (-90, 0), (2, 5, 10, 15, 20, 25, 30),
                          (-90, -60, -30, 0), "Frequency (kHz)", "Notch output / stage 1 (dB)")
    use = f <= 30000
    trace(drawing, f[use] / 1000, db[use], x, y)
    notch = model["notch_db_at_20000_hz"]
    drawing.add(Circle(x(20), y(notch), 4, fillColor=RUST, strokeColor=None))
    label(drawing, x(20) + 15, y(notch) + 10, f"{notch:.1f} dB at 20 kHz", color=RUST)
    renderSVG.drawToFile(drawing, str(FIGURES / "notch.svg"))

    drawing, x, y = chart((0, 5), (-.4, 3.5), range(6), (0, 1, 2, 3),
                          "Time (ms)", "CH1 voltage (V)")
    trace(drawing, *bread_zoom, x, y)
    label(drawing, x(4.95), y(3.33), "3.16 V sample maximum", color=RUST, anchor="end")
    renderSVG.drawToFile(drawing, str(FIGURES / "breadboard.svg"))

    drawing, x, y = chart((0, 12), (0, 500), (0, 2, 4, 6, 8, 10, 12),
                          (0, 100, 200, 300, 400, 500), "Frequency (kHz)", "CH1 amplitude (mV RMS)")
    f, rms = pcb_fft
    use = f <= 12000
    trace(drawing, f[use] / 1000, rms[use] * 1000, x, y, width=1.35)
    for ix, hz in enumerate(TONES):
        close = np.flatnonzero(abs(f - hz) <= 100)
        peak = close[np.argmax(rms[close])]
        drawing.add(Circle(x(f[peak] / 1000), y(rms[peak] * 1000), 3.5, fillColor=RUST, strokeColor=None))
        dy = -26 if ix == 1 else 8
        dx = 12 if ix == 1 else 4
        label(drawing, x(f[peak] / 1000) + dx, y(rms[peak] * 1000) + dy, f"{hz} Hz", size=14)
    label(drawing, x(6) + 9, y(148) + 10, "6.00 kHz", size=14)
    renderSVG.drawToFile(drawing, str(FIGURES / "pcb-spectrum.svg"))

    _, raw, bins, fitted = led
    drawing, x, y = chart((1.6, 3.25), (-10, 170), (1.6, 2, 2.4, 2.8, 3.2),
                          (0, 40, 80, 120, 160), "LED forward voltage (V)", "LED current (mA)")
    for v, i in zip(*raw):
        if 1.6 <= v <= 3.25 and -10 <= i * 1000 <= 170:
            drawing.add(Circle(x(v), y(i * 1000), 1.5, fillColor=DOTS, strokeColor=None))
    for v, i in zip(*bins):
        drawing.add(Circle(x(v), y(i * 1000), 2.5, fillColor=TEAL, strokeColor=None))
    trace(drawing, fitted[0], fitted[1] * 1000, x, y, color=RUST)
    label(drawing, x(1.66), y(159), "Raw ramp", color=INK, size=14)
    drawing.add(Circle(x(1.64), y(161), 2, fillColor=DOTS, strokeColor=None))
    label(drawing, x(1.66), y(143), "20 ms averages", color=TEAL, size=14)
    label(drawing, x(1.66), y(127), "Scope-only fit", color=RUST, size=14)
    renderSVG.drawToFile(drawing, str(FIGURES / "led-iv.svg"))


def photo(path, out, *, crop=None, max_size=(1800, 1100), rotate=0):
    with Image.open(FINAL / path) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        if crop:
            image = image.crop(crop)
        if rotate:
            image = image.rotate(rotate, expand=True)
        image.thumbnail(max_size)
        image.save(FIGURES / out, quality=92, optimize=True)


def main():
    FIGURES.mkdir(exist_ok=True)
    kicad = Path(os.environ.get("PORTFOLIO_KICAD", r"C:\Program Files\KiCad\9.0"))
    vendor = Path(os.environ.get("PORTFOLIO_MCP6001_MODEL", str(ROOT.parent / "MCP6001.lib")))
    sources = {"breadboard_receiver": LABS / "Lab 3 Milestone 2/scope_20.csv",
               "pcb_receiver": FINAL / "r26.csv",
               "breadboard_transmitter": FINAL / "scope_17.csv",
               "pcb_transmitter": FINAL / "trans23.csv",
               "led_sweep": LABS / "Lab 4/scope_0.csv"}
    bread, zoom, _ = receiver(sources["breadboard_receiver"])
    pcb, _, spectrum = receiver(sources["pcb_receiver"])
    spice = simulate(kicad, vendor)
    led = led_fit(sources["led_sweep"])
    transmitters = {}
    for name in ("breadboard_transmitter", "pcb_transmitter"):
        t, v = capture(sources[name], "second")
        f, rms = fft(t, v, "hann")
        peak = int(np.argmax(rms[1:])) + 1
        transmitters[name] = {"samples": len(t), "dominant_bin_hz": float(f[peak]),
                              "dominant_v_rms": float(rms[peak]),
                              "channel": "CH1" if name.startswith("breadboard") else "CH2"}
    if sources["breadboard_transmitter"].read_bytes() != (LABS / "Lab 3 Milestone 2/scope_17.csv").read_bytes():
        raise ValueError("The December and November scope_17 exports no longer match.")

    figures(zoom, spectrum, spice, led)
    photo("20261204_160612.jpg", "receiver-boards.jpg", crop=(195, 555, 3700, 1685))
    photo("20261204_160708.jpg", "receiver-detail.jpg")
    photo("image copy.png", "schematic-markup.jpg", crop=(25, 267, 1500, 875), max_size=(1500, 1100))
    photo("PCB_fixed_marked.jpg", "routing-markup.jpg", crop=(40, 55, 594, 1210), max_size=(1250, 900), rotate=-90)
    downloads = FIGURES / "downloads"
    downloads.mkdir(exist_ok=True)
    for path in (sources["breadboard_receiver"], sources["pcb_receiver"], sources["led_sweep"]):
        shutil.copyfile(path, downloads / path.name)

    result = {"sources": {name: {"path": path.relative_to(ROOT).as_posix(),
                                  "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                          for name, path in sources.items()},
              "simulation": spice[0], "breadboard_receiver": bread, "pcb_receiver": pcb,
              "transmitters": transmitters, "led": led[0],
              "pcb_nets": {"class_order": verify_pcb_pads(ORIGINAL_BOARD),
                           "replacement": verify_pcb_pads(FINAL / "receiver_pcb.kicad_pcb")}}
    (ROOT / "review/final-measurements.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("Rebuilt portfolio figures and final-measurements.json.")


if __name__ == "__main__":
    main()
