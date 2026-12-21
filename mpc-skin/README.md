# Fatstack 1.1

Fatstack by FreqHeads is a stereo saturation and peak-compression effect. Shape the sound with Gain, Fatness and Color; blend with Mix and manage levels with Auto Gain and Output.

New instances and all seven factory presets use **1× oversampling**, Auto Gain Off and Mix 100%. Optional 2×, 4× and 8× modes remain available. Saved projects retain their explicit settings; factory presets preserve Output trim. Gain spans −36…+36 dB and Output spans −24…+12 dB.

The 1280×628 page retains its layout and touch targets. Meters preserve 65 display states and knobs rotate continuously; every texture stays below 16384 pixels. Oversampling closes on any selection, including the current choice; Mix closes about 400 ms after edits stop. Outside taps dismiss either popup. All 17 parameter IDs, CnFs identity, Q-Links and 32-frame latency remain stable.

Version 1.1 improves Color, Gain, silence/wake behavior and host lifecycle handling. The native 285-recording panel and 81 actual Mac VST3 recordings match the reference sample for sample. Panels overlap. A 384 kHz reference-instability case remains a mismatch; universal identity is unproven. See [comparison results](../measurements/binary100-refinement-2026-12-18/README.md) and the version-specific hardware records in tested.json.

Requires MPC OS 3.10.1+ with Enable Enhancements and External Plugin Support. The published 1.1.0 build is user-verified on MPC XL (Gen2), OS 3.11.0.12, on December 18, 2026. UI fit, 1× defaults, audio/controls, presets, both popups, Q-Links and save/reload passed. Gen1 is unverified. The preview is a composition of shipped assets, not a hardware capture. Original code is MIT licensed; third-party notices are included.

Build in an isolated stage with `python3 scripts/build_mpc.py --sdk /path/to/mpc-plugin-builder-sdk`. The installed SDK folder is `FreqHeads - VST - Fatstack`. See [1.1 release record](../measurements/releases/1.1.0/README.md).

## Source layout

Skin generators and preview code live in `mpc-skin/scripts/`; fonts and source
artwork belong under this directory as well. General build, test and comparison
commands live in the repository's `scripts/` directory. SDK-required project
inputs and generated `skins/` / `Plugin Skins/` outputs keep their package layout.

## UI image memory

Gain, Fatness and Color share one static metal face and one small pointer image.
Native `RotatingImage` controls rotate the pointer continuously, and non-interactive
`HaloDisplay` arcs show each value. The active ring is solid yellow rather than
the previous baked gradient/glow. Bipolar Gain overlays and all parameter bindings
are preserved. The supplied previews illustrate the asset composition; they are
not captures of the firmware renderer.

Output and the Mix popup use native `TrackAndThumb` sliders with static tracks
and small moving caps; Mix reveals a narrow yellow fill image. Popup dimming
uses a translucent component background rather than a full-screen texture.
All four meter channels share native, read-only LED definitions. Conditional
visibility preserves the former 65 display states, uneven dB scale, whole LED
segments and per-channel clipping indication. Meter rectangles use native colour
fills, so no meter textures are loaded. Popup panels and choice rows also use
native fills and fixed text, with simpler square borders. Fixed captions avoid
the firmware's empty external-plugin menu labels; transparent buttons retain the
original full-size touch targets and selected-choice dismissal.

Summing width × height × 4 for each distinct referenced image gives **3.87 MiB** (about **4.06 MB**),
down from **51.79 MiB** (93%). The earlier shared-fader and native-knob
checkpoints were **21.74 MiB** and **7.43 MiB** respectively. This estimates one decoded RGBA copy per image;
it excludes host caches, rendering buffers, alignment and instance sharing.
It is not an on-device memory measurement. Knob motion is native and continuous; no reduced-frame knob strip is used.

The skin regression checks cover image sharing, the decoded-image budget,
slider endpoints and travel, native knob assets/arcs, bindings, modal dismissal
and existing meter/brand contracts. All 65 normal and clipped LED states reproduce
the frozen decoded-pixel hashes of the previous filmstrips; this checks the
layout and thresholds, not firmware execution of the visibility handles. On-device acceptance for this revision is still pending: check fader
appearance, pointer endpoints/rotation, arc direction, touch/drag/Q-Link operation,
both popups, meter transitions/independent clip flags, UI responsiveness and
measured memory on the installed MPC firmware. Native meters instantiate more UI
objects than filmstrips; the image estimate excludes that object overhead. The
full-resolution background is unchanged and alone occupies 3.22 MB decoded, so a
sub-2 MB image budget would also require changing it. The published 1.1 hardware validation applies to its
original skin, not these later changes.
