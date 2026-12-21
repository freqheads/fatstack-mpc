# Release notes

These notes summarize changes that matter when using or developing Fatstack.
For comparison evidence, see [sound and validation](docs/RESEARCH.md).

## Unreleased

- Reduce the MPC skin's estimated decoded image footprint from 51.8 to 3.9 MiB
  with shared knob artwork, native rotating pointers/arcs, fader tracks/thumbs,
  LED meter segments and popup fills/text. The full-resolution background remains.
  Knobs move continuously; active rings use solid yellow instead of the former
  gradient/glow, and popup borders are simpler. All 65 normal/clipped meter
  layouts match the former artwork. This is an asset-based estimate; firmware
  rendering, responsiveness and actual memory validation are pending.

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
