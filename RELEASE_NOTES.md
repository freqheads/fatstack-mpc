# Release notes

These notes summarize changes that matter when using or developing Fatstack.
For comparison evidence, see [sound and validation](docs/RESEARCH.md).

## Unreleased

- Enable the measured adaptive limiter-only oversampling path in normal MPC
  source builds. Selecting 2×/4×/8× sets the maximum factor; there is no extra
  Adaptive switch. The default and all seven factory presets remain **1×**.
- Keep the tonal/dynamics core at host rate, preserve the 32-frame latency and
  retain the existing graph when loading older saved chunks. Reuse the shared
  DSP Lab Float FIR, history and variation-guard components.
- Integrate the eligibility-first controller optimization. Earlier standalone
  MPC XL studies measured about 1.42–1.73× released-1× CPU at a 4× ceiling and
  1.58–2.03× at an 8× ceiling; these are workload ranges, not in-app CPU claims.

This source integration is not a new release or device-verification claim.
In-app listening, passband/startup limits and ARM32 execution remain open; see
[research status](docs/RESEARCH.md).

## 1.3.0

- Restore selected-parameter outlines through each control's native focused
  background, preserving the orange border pixels, narrow Output outline and
  footer label fit.
- Draw the oversampling arrow in its popup button and the selected-row highlight
  in its close target, so interactive widgets paint their own indicators.
- Keep the existing audio, parameter IDs, Q-Links and touch bounds. Estimated
  decoded UI image storage is 9.19 MB versus 8.48 MB in 1.2.0, using shared,
  native-size focus backgrounds.

- Enable the CMSIS-DSP f64 FIR backend for ARM64 MPC oversampling, retaining
  the existing backend on ARM32. The measured MPC XL standalone benchmark used
  21.8–24.4% less processing time at 2×–8×; this is not an MPC app CPU-meter
  result. The default remains 1×, which bypasses this FIR work.
- Preserve the sound, parameter IDs, presets, saved-project choices and latency.
  The actual native release build matched the frozen comparison cohort exactly:
  160 cases and 3,932,160 Float words, with zero unequal words.
- Update the product description to explain the musical uses of Fatness, Color,
  Mix and level matching. Changes and validation remain in these release notes.

The UI fixes were user-verified on MPC XL, OS 3.11.0.12, in the preceding
1.2-version CMSIS candidate. The diagnostic badge is absent from 1.3.0.
The exact published 1.3.0 package subsequently passed a user-reported smoke test
on MPC XL (Gen2), OS 3.11.0.12, after installation and app restart. ARM32
hardware remains unverified. [Device receipt](measurements/releases/1.3.0/DEVICE-VERIFICATION.json).
Native SDK host checks and universal Mac VST3 validation pass. The benchmark
and finite comparison cohorts do not establish universal sound equality or
loaded-project CPU savings. [Release validation](measurements/releases/1.3.0/README.md).

## 1.2.0

- Shrink the estimated MPC UI image cache from **54.30 MB to 8.48 MB**
  (**51.79 MiB to 8.08 MiB**, an **84.4% reduction**) by reusing knob artwork,
  rotating pointers, native fader tracks/thumbs, narrow shared meter strips,
  cropped full-resolution ring tiles and native-size popup/focus artwork.
  This sums one decoded RGBA copy per referenced image; actual MPC process memory
  also includes UI objects, buffers and host caching.
- Keep the full-resolution background, meter colours/uneven dB scale and all 65
  normal/clipped meter display states. Knobs now move continuously; their active
  rings use solid yellow instead of the former gradient/glow. Popup borders are
  simpler, with the original touch targets and dismissal behavior.
- Keep decorative ring artwork behind the knobs' editable surface so it cannot
  intercept knob touches. Render static images and ring tiles at native size to
  avoid enlarged, fuzzy borders. The final candidate is user-verified on MPC XL.
- Add orange outlines to the active data-wheel target, including the popup Mix
  slider. The Output outline fits the fader more closely. Touch actions select the corresponding control without adding plugin
  parameters.
- Keep level bars moving after clipping; only the red clip indication holds for
  750 ms. Restore the Oversampling popup's selected-item artwork.
- Include the Oversampling, Auto Gain and Mix labels inside their orange focus
  outlines, fitted to the lettering without the extra left padding. Tapping a label selects that control for the data wheel while the
  value/toggle touch targets retain their positions.
- Preserve the sound, plugin identity, parameter IDs, presets, 1x defaults and
  saved-project compatibility. Runtime primitives now use the pinned DSP Lab
  implementation, with exact source-parity checks under the tested compiler
  settings. This is an MPC UI and shared-code maintenance release.

Build, package, skin and native host checks are recorded with the release.
The exact 1.2.0 candidate is user-verified on MPC XL (Gen2), OS 3.11.0.12,
after installation, verification of all 76 installed files and an app restart.
This covers the final UI acceptance after the touch, meter, popup and outline
fixes. Gen1, measured process RAM and hardware CPU benchmarking remain unverified.
[Release validation](measurements/releases/1.2.0/README.md).

## 1.1.0

Fatstack is very close sonically to Sausage Fattener. The final qualification
matches every sample in 285 native regression recordings and 81 actual Mac
VST3 recordings, across overlapping panels.

- Correct Color targets, coefficient timing and changes made while a stage
  sleeps. This fixes the identified tone and transition discrepancies.
- Correct Float rounding and the independent clocks used by Gain, compression,
  makeup and limiting. Controls recover coherently after silence.
- Preserve the intended processing state across reset/reactivation, block-size
  changes and sample-rate setup. MPC scratch storage grows outside processing.
- Keep extreme dry input with positive Output trim from overflowing the MPC's
  final Float output. One 384 kHz stress case remains different because the
  reference emits NaNs while Fatstack stays finite.
- Preserve the 1.0 interface, IDs, presets, −36…+36 dB Gain mapping, Output trim,
  1× defaults and 32-frame MPC wrapper latency.

The exact 1.1 build was user-verified on MPC XL (Gen2), OS 3.11.0.12, including
audio, controls, presets, popups, Q-Links, meters and project save/reload.
Gen1 and a measured hardware CPU benchmark remain unverified. Finite matching
tests do not establish universal identity or every wrapper/architecture setting.
[Release downloads](https://github.com/freqheads/fatstack-mpc/releases/tag/fatstack-mpc-v1.1.0)
and [package-specific validation](measurements/releases/1.1.0/README.md).

## 1.0.0

- Default new instances and all seven factory presets to 1× oversampling;
  retain optional 2×, 4× and 8× modes and saved project choices.
- Reduce MPC filmstrips to 65 frames so textures fit the OpenMPC size guideline,
  preserving the Gain–Fatness–Color layout and touch targets.
- Correct normalized Gain to −36…+36 dB. Legacy plain-value states preserve
  levels within Float precision; old external normalized automation outside
  the center needs review.
- Retain FreqHeads branding, stable plugin identity, preset Output preservation,
  MIT licensing and third-party notices.

This version also had user verification on MPC XL (Gen2). Its matching results
and hardware record remain separate from the later 1.1 qualification.
[Release record](measurements/releases/1.0.0/README.md).

## Earlier development

The 0.2 series replaced the initial approximate signal path with measured
high-pass filtering, compression, Color shaping and soft limiting. Later work
corrected long-idle and short-initial-silence control recovery, meter wake,
popup dismissal and preset/state behavior. Those checkpoints improved the
tested response but retained numerical regressions and unresolved Color cases.

The [dated study index](measurements/INDEX.md) retains exact versions, failed
alternatives and full measurements. Historical session notes and validation
receipts are archived there rather than mixed into the current user guides.
