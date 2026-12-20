# FATSTACK 0.2.0 measured model upgrade

FATSTACK's DSP has been rewritten and rebuilt for MPC hardware and universal macOS VST3. The actual compiled plugin is substantially closer to the local Sausage Fattener 1.4.1.0 reference. **It is still not an exact waveform match.**

## Actual compiled before/after results

The primary measurements use complete renders, no time alignment, and no gain normalization. Silence is excluded from the audio means.

| Cohort | Audio cases | Mean absolute RMS level error, baseline → v0.2.0 | v0.2.0 median relative waveform residual |
|---|---:|---:|---:|
| Full rate/block matrix | 441 | 8.65985 → 0.00972 dB | −45.43 dB |
| 25-setting 44.1 kHz grid | 225 | 10.09795 → 0.01090 dB | −43.60 dB |
| Synthetic musical probes | 98 | 6.73892 → 0.00863 dB | −41.04 dB |

These are error measurements, not percentages of sonic similarity. The fixed comparison convention is reference factory Gain=0.5 normalized and candidate Gain/Output=0 dB. Additional gain measurements support the reference mapping of approximately 72*(normalized−0.5) dB over the measured settings.

The first-0.5-second-excluded diagnostic has mean level error 0.00524 dB and median waveform residual −53.45 dB. It is reported separately and does not replace the complete-render results.

## Full-spectrum coverage

Eighty-one additional warmed renders use quiet broadband noise and quiet/moderate logarithmic chirps, nine control settings, and three rates. They cover 20 Hz to 0.49 times each rate: **21.609 / 23.520 / 47.040 kHz** at 44.1 / 48 / 96 kHz. Spectral windows include the full sweep endpoints. All 1,296 individual audible-band cases are above the −120 dBFS reference-energy floor.

| Rate | Mean error across 16 audible bands | Largest individual audible-band error | Mean near-Nyquist error |
|---|---:|---:|---:|
| 44.1 kHz | 0.001838 dB | 0.023826 dB | 0.005491 dB |
| 48 kHz | 0.001761 dB | 0.013590 dB | 0.004511 dB |
| 96 kHz | 0.002835 dB | 0.041650 dB | 0.001883 dB |

See the [frequency-resolved report](spectrum/README.md), including per-band CSVs, phase-sensitive error power, and onset waveform differences. Small spectral-level errors do not establish waveform identity.

## Remaining mismatch

- None of the 441 non-silence matrix cases meets the raw maximum-sample-error criterion of 1e-6.
- Worst raw level error is 0.06401 dB. One cold-start, high-Fatness 96 kHz noise case still has an isolated maximum sample difference of approximately 0.70 full scale; after the first 0.5 seconds, its largest difference is approximately 0.0235.
- Very low-level idle behavior, finite-precision filter behavior, and residual control/startup and dynamics differences remain. Cold-start behavior describes this offline host's reset sequence and may differ in other DAWs.
- The identification and broad grid share some settings/probe families. Additional regression data is recorded separately; this is not a blind-listening study or a universal equivalence proof.
- The new MPC build has not been installed or audio-tested on hardware. Intel is cross-compiled; runtime measurements are from Apple Silicon.

## Validation and builds

MPC package validation reports zero errors/warnings. The native MPC host simulator passes 19 checks, with zero warnings/failures. A dedicated actual-source test passes **3,726,800 sanitizer stress sample checks** and **304,920 identical-input in-place/out-of-place sample checks**, with exactly zero aliasing difference. This resolves the SDK simulator's separate level INFO, which compares different generated inputs. VST3 scanning, all seven presets, mono/stereo, 44.1/48/96 kHz, 32/128/512-frame blocks, state restoration, invalid state, and unload pass. The final VST3 ad-hoc signature verifies.

- [MPC package](../../dist/0.2.0/fatstack-0.2.0-mpc.zip)
- [Universal Mac VST3](../../dist/0.2.0/FATSTACK.vst3) and [ZIP](../../dist/0.2.0/fatstack-0.2.0-macos-vst3.zip)
- [Actual compiled upgrade report](upgrade-analysis/REPORT.md), [JSON](upgrade-analysis/results.json), and [CSV](upgrade-analysis/cases.csv)
- [Actual-source sanitizer report](model/native-sanitizer.json) and [test notes](model/native-test-notes.md)
- [MPC simulator log](mpc-host-sim.log), [MPC build log](mpc-build.log), and [VST3 checks](vst3-validation.log)
- [Final source/binary/package provenance and audio hashes](release-provenance.json)
- [Architecture, parameter compatibility, and timing](MODEL.md)

Use `release-0.2.0/` and `spectrum/analysis-v020-*` for final measurements. Earlier candidate, prototype, and `final-matrix*` directories are exploratory iterations, preserved for provenance.

Source SHA-256: `39e5d86ff83e7f1d30099da48903bd5cfcbb8f92fafe5c4e760f6da732929b53`.

The previous 0.1.0 build and installed MPC plugin are preserved. This candidate is saved for review; no MPC update or restart was performed.
