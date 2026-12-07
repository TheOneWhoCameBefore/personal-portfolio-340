# EC EN 340 final portfolio review

December 4, 2026. Final PDF due December 10 at 10:00 p.m. MST, as confirmed by Joshua. The course upload location is unconfirmed. Joshua’s review of the revised first-person wording and partner attribution is pending.

## Receiver records

| Capture | Hardware and channel | Recovered setup |
|---|---|---|
| scope_20.csv | Breadboard receiver, CH1 | Lab laser. Output trace and instrument F1 are saved. Probe point and reference, exact optical setup, and analog bandwidth are unconfirmed. |
| r26.csv | Replacement receiver PCB, CH1 | Joshua recalls the four-pin 3.3 V, GND, RX, and TX interface. Corrected KiCad puts RX on J3 pin 3 and J8. The exact scope probe point and reference, optical drive and distance, scope range, and analog bandwidth are unconfirmed. |
| scope_17.csv | Breadboard transmitter, CH1 | The December and November copies have the same SHA-256. The strongest Hann bin is 2.000 kHz. Exact probe point and drive are unconfirmed. |
| trans23.csv | Final PCB transmitter, CH2 | The strongest Hann bin is 1.999 kHz. Exact probe point, reference, stimulus, and bandwidth are unconfirmed. |

The Lab 3 report, pp. 7–10, attributes scope_20.csv to the mounted 40 ft PCB test. Joshua identified that export as breadboard data. The final uses the capture assignment he supplied and leaves the distance unconfirmed for both records. r25, r27, scope_21, scope_31, and trans22_2 are excluded from final performance claims.

The rectangular FFT of scope_20 reproduces the report’s three fundamental bins (349.956, 348.906, 368.617 mV RMS) and 0.477 dB three-tone spread. Searching all bins above DC through the 50 kHz Nyquist limit, excluding ±100 Hz around each of the three tones and retaining harmonics, gives 135.321 mV near 6 kHz and a 213.585 mV margin. The report gives 214.7 mV using a different largest bin near 10.91 kHz. Its exclusion implementation is unspecified. The F1 export repeats at 396.881 mV in 19 bins, consistent with a display ceiling. The raw trace repeatedly levels near 3.145 V in the displayed 0–5 ms window. The saved input and stage/rail channels needed to diagnose analog clipping are unavailable.

The replacement r26 spectrum gives 447.602, 465.290, and 355.091 mV RMS at the player tones and 148.532 mV RMS near 6 kHz outside those tone bands. The difference is 206.559 mV, with a 2.348 dB three-tone spread. The Hann-coherent-gain calculation gives 0.942 dB of spread. These are full-record peak-bin amplitudes and depend on the window and burst timing. The Lab 3 report describes a 1.25–3.636 kHz player band, a 3 dB spread target, and a minimum 100 mV margin in its FFT comparison. The saved captures support no source-off noise floor, fixed-amplitude hardware sweep, or measured input-referenced gain.

## SPICE, KiCad, and LED checks

- The archived receiver deck ran in ngspice 45.2 using the supplied Microchip MCP6001-family model. Its original 5 ms transient gives 3.216 V peak-to-peak at out relative to virtual ground. A 40 nA AC-only photodiode stimulus with DC ambient bias retained gives −77.002 dB from s1_out to notch_out at 20 kHz and a 6.673 dB full receiver transimpedance spread across the modeled player band.
- Both the PCB pad assignments and KiCad schematic netlist exports confirm the change from GND to /vgnd at U1 pins 3 and 5, R8 pad 2, and C5 and C13 pad 1. U1 pin 4 stays on GND. The corrected receiver test point J8 now shares /rx with J3 pin 3. R1 runs from transmitter driver J1 pin 8 to GND and carries a generic CAD value. Joshua recalls fitting a 1 kΩ resistor on the replacement. Its fitted reference and the reason for the value remain unconfirmed.
- The Lab 4 report identifies CH2 at the anode and CH1 at the cathode above the nominal 10 Ω resistor, both referenced to circuit ground. The saved Qucs-S schematic supports the series topology and nominal sense value. The F1 channel does not match CH2 minus CH1, and an independent CH2 zero and measured sense resistance are unavailable. The new baseline is −0.15682 V from 489 quiet CH1 samples. The fit uses 26 averages over −0.800 to −0.280 s with 16.69–141.94 mA averaged current. Its RMS voltage residual on those averages is 27 mV.
- The new LED fit uses no DMM readings for offset or fitting. At 5.0 V it predicts 10.814 mA for 270 Ω and 113.259 mA for 22 Ω. The measured currents reported in Lab 4 were 11.0 mA and 116.0 mA. The calculated LED voltages from those measurements are 2.030 V and 2.448 V. The 270 Ω point is an extrapolation. The original calibration sequence is unknown, so the readings are described as a bench comparison.

## Final verification

| Criterion | State | Evidence |
|---|---|---|
| Introduction, four artifacts, and navigation | Ready | Pages 1–7. The four artifacts start on pages 2, 3, 4, and 7. The PCB diagnosis, reroute, and retest run across pages 4–6 under one contents entry. |
| Engineering evidence and revision | Ready | Original board photos and markup, reconstructed plots, selected raw captures, and the measurement feedback reflection. Values and setup unknowns appear alongside each result. |
| Design Journey, two BYU Aims, and AI disclosure | Ready for author review | Page 8 includes both BYU Aims, instructor feedback, Joshua’s documented November review and December capture identification, and the updated AI disclosure. |
| Course upload | Unverified | December 10 at 10:00 p.m. MST confirmed. Course location and receipt are still open. |

The numerical details and source file hashes are in [final-measurements.json](final-measurements.json). The exported PDF checks and SHA-256 are in [final-pdf-validation.json](final-pdf-validation.json). November PDFs match the archived November 10 SHA-256.

The Phase 3 PDF was exported in Chrome, opened directly with pypdf, and rendered with Poppler at 125 dpi. Pages 1–8 were inspected for headings, figure labels, captions, page breaks, contrast, and footers. The PDF validator followed all five cover links to pages 2, 3, 4, 7, and 8 and checked the matching printed numbers, source hashes, measurement claims, and attribution. The local build passed static validation and direct-file browser checks. The seven-page December baseline is in commit `e8ff5ba`. The Checkpoint 2 submission PDF remains the November reference.
