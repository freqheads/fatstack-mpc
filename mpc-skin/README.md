# Fatstack 1.2

Fatstack by FreqHeads is a stereo saturation and peak-compression effect. Shape the sound with Gain, Fatness and Color; blend with Mix and manage levels with Auto Gain and Output.

New instances and all seven factory presets use **1× oversampling**, Auto Gain Off and Mix 100%. Optional 2×, 4× and 8× modes remain available. Saved projects retain their explicit settings; factory presets preserve Output trim. Gain spans −36…+36 dB and Output spans −24…+12 dB.

The 1280×628 page retains its layout and touch targets. Meters preserve 65 display states and knobs rotate continuously; every texture stays below 16384 pixels. Oversampling closes on any selection, including the current choice; Mix closes about 400 ms after edits stop. Outside taps dismiss either popup. All 17 parameter IDs, CnFs identity, Q-Links and 32-frame latency remain stable.

Version 1.1 improves Color, Gain, silence/wake behavior and host lifecycle handling. The native 285-recording panel and 81 actual Mac VST3 recordings match the reference sample for sample. Panels overlap. A 384 kHz reference-instability case remains a mismatch; universal identity is unproven. See [comparison results](../measurements/binary100-refinement-2026-12-18/README.md) and the version-specific hardware records in tested.json.

Requires MPC OS 3.10.1+ with Enable Enhancements and External Plugin Support. The published 1.1.0 build is user-verified on MPC XL (Gen2), OS 3.11.0.12, on December 18, 2026. UI fit, 1× defaults, audio/controls, presets, both popups, Q-Links and save/reload passed. Gen1 is unverified. The preview is a composition of shipped assets, not a hardware capture. Original code is MIT licensed; third-party notices are included.

Build in an isolated stage with `python3 scripts/build_mpc.py --sdk /path/to/mpc-plugin-builder-sdk`. The installed SDK folder is `FreqHeads - VST - Fatstack`. See [1.2 release record](../measurements/releases/1.2.0/README.md).

## Source layout

Skin generators and preview code live in `mpc-skin/scripts/`; fonts and source
artwork belong under this directory as well. General build, test and comparison
commands live in the repository's `scripts/` directory. SDK-required project
inputs and generated `skins/` / `Plugin Skins/` outputs keep their package layout.

## UI image memory

Gain, Fatness and Color share a full-resolution metal face and pointer. The
illuminated rings use 27 tightly cropped, native-size image tiles with all 65
animation positions. The editable knob is drawn above its decorative images so
those images cannot block touches.

Popup panels and selected-choice images match their screen dimensions. In the
released 1.2.0 skin, orange wheel-focus borders use small, native-size edge images; Output's outline is 96
pixels wide with a 2-pixel stroke, while its original 148-pixel touch area remains.
No static artwork or ring tile is enlarged. Four meter channels share two
1-pixel-wide filmstrips stretched horizontally; those files are unchanged from
the user-confirmed working meter candidate and retain all normal/clipped states.

The released 1.2.0 decoded-image estimate is **8.08 MiB (8.48 MB)** versus **51.79 MiB
(54.30 MB)** in 1.1.0, an **84.4% reduction**. This estimates one RGBA copy per
image path, excluding UI objects, buffers and host sharing. The smaller 4.06 MB
and 4.78 MB prototypes had device rendering/touch problems; their receipts are
retained alongside the current candidate in `docs/validation/`.

Tests reconstruct all native-resolution ring frames and all 65 normal/clipped
meter frames, check frozen pixel hashes, require 1:1 static imagery and verify
that decorative widgets do not cover the knobs' editable surfaces. The exact
1.2.0 candidate was installed, read back byte for byte and restarted on MPC XL
(Gen2), OS 3.11.0.12. The user accepted the final UI on 2026-12-21.
This is user-reported functional acceptance; actual process RAM and CPU usage
were not benchmarked. The
full-resolution background alone occupies 3.22 MB decoded.

The level bars follow a 300 ms release envelope immediately after a peak. Only
clip flags hold for 750 ms. Native radio buttons choose oversampling, while the
selected row's close target paints its selected appearance. Footer outlines include the labels as well as the
values/toggle; label taps focus the control for the data wheel, while the value
fields continue to open their popups.

Footer focus outlines stop at the left edge of their label lettering; label taps
continue to select the same data-wheel target.

## Selection indicators

The current source draws borders through each control's native focused
background. The oversampling opener paints its own arrow, and the selected
popup row's close button paints the selected-row image in both button states.
This removes separate indicator images beneath interactive controls. Control
bounds, Q-Links, parameter IDs and audio binaries are unchanged.

The full-size focus backgrounds preserve the released border pixels and share
one image across all three main knobs. Estimated decoded image storage is
9,191,856 bytes (9.19 MB), up from the released 1.2.0 estimate of 8.48 MB.
The user accepted the indicators on MPC XL, OS 3.11.0.12, with the CMSIS test
binary after installation, readback verification and an app restart. The temporary
diagnostic badge was removed before merging; the rendering changes are otherwise
identical. See the [verification record](../docs/validation/ui-indicators-verified.json)
for the tested build and scope.
