# Automatic oversampling feasibility

**Result: CPU savings are real, but these automatic rules are not qualified to
replace the released selector.** No production code, UI, presets or device
installation changed. This study uses the actual released Fatstack 1.3 native
CMSIS audio library, not a model of its sound.

Correction: the original interpretation of the MPC rate cap was wrong. The
canonical desktop core caps at384kHz, but `sync_core.py` already raises the
generated MPC core to3.072MHz. The released1.3 MPC source therefore handles
96kHz/8x without that cap. All96kHz numerical results remain valid; no audio
measurement changes. The note in the original diagnostics/capture is superseded
by [the erratum](results/ERRATA.json). The rate-dependence and reset findings remain.

## What was tested

The [frozen plan](PLAN.json) compares fixed 1x/2x/4x and three candidate rules
against fixed 8x: Color alone, input high-frequency energy alone, and that energy
combined with input peak, Gain, Fatness and Color. Automatic rules start at 8x,
hold lower requests for 250 ms, and use the released 512-frame crossfade. The
FFT is DSP Lab's parameterized 256-point plan, evaluated separately per channel
so antiphase stereo cannot cancel the detector input. No extra lookahead is used.

The input panel contains nonmusical diagnostic tones, two-tone interference,
filtered/wide noise, sweeps and decaying noise transients. There are 96 source/
control/rate combinations in the screen and 24 alternate-recipe combinations
with new frequencies/seeds, stereo imbalance/polarity, level changes and control
automation at callbacks 37/511. Policies and gates were not retuned on this panel.
The 698 comparisons reuse inputs and references; they are not independent
experiments, listening trials or commercial-reference comparisons.

Every original stereo Float sample is scored, including startup, switching,
silence and tails. There is no fitted delay, gain, normalization or omission.
The declared 32-frame plugin latency is retained without compensation because
both sides have it. The engineering screen requires residual RMS <= -70 dBFS,
peak <= -45 dBFS, worst 10 ms RMS <= -55 dBFS and SNR >= 60 dB for references
above -80 dBFS. **These are conservative engineering gates, not validated hearing
thresholds.** Failure alone does not prove an audible difference.

## CPU and fidelity result

Native Mac ARM64, 48 kHz stereo, 128-frame callbacks; four scenarios and four
alternating A/B, B/A pairs each. Timings include the controller/FFT and actual
wrapper crossfades when they occur; construction and three clip warmups are
outside timing. Raw process-CPU batches use DSP Lab's benchmark API. Only this
study's timing runs were serial; no machine-wide exclusive CPU window or
hardware/app deadline qualification is claimed.

| Path | Scenario median CPU reduction versus 8x |
| --- | ---: |
| Fixed 2x | 74.0–74.2% |
| Fixed 4x | 48.9–49.9% |
| Color rule | 49.6–74.0% |
| Spectral rule | -3.4–69.4% |
| Combined rule | -3.0–46.8% |

A negative reduction is a slowdown. The combined rule's median across the four
scenario medians is a 2.4% slowdown; it frequently retains 8x and adds detector
work. These are native processing-time results, not MPC CPU-meter percentages.

The following fidelity counts combine the screen and alternate-recipe panel
at 44.1/48/96 kHz, all within the generated MPC core’s3.072MHz cap:

| Rule | Passes / cases | Cases actually using 2x or 4x | Passes among those cheaper cases |
| --- | ---: | ---: | ---: |
| Color | 24 / 120 | 96 | 0 |
| Spectral | 66 / 120 | 54 | 0 |
| Combined | 84 / 120 | 36 | 0 |

All passing automatic cases remained at 8x throughout. Thus no tested policy
establishes both the declared fidelity screen and meaningful CPU savings.
This rejects these rules with the current wrapper, not every possible adaptive
oversampler. Fixed 2x/4x also fail the strict screen in all 96 applicable screen
cases each; 8x itself is only the highest supported factor, not proven ideal sound.

## Why a smarter detector is insufficient on its own

1. **Different factors change more than the visible high-frequency residue.**
   The entire nonlinear core, including filters and control/dynamics state,
   runs at the multiplied rate. An 83 Hz sine at Fatness30/Color20/Gain-6 dB
   has about 0.87 dB different measured fundamental magnitude at 4x versus 8x
   in the diagnostic 0.5–1.2 s window. This is an unfitted secondary measurement;
   complete-record failures remain primary. A rule based only on input HF energy
   cannot establish preservation of that low-frequency response.
2. **Changing modes resets the destination engine.** The existing 512-frame
   crossfade does not preserve its prior nonlinear state. Forced switches on
   a 997 Hz sine produce about -1.6/-1.7 dBFS peak residual versus uninterrupted
   8x, with -23.3/-23.2 dBFS RMS in the 0.75–1.0 s diagnostic window. These
   are output differences, not output peak levels or human listening verdicts.
3. **The compressor has a rate-dependent physical response.** Its measured
   legacy attack/release decay is fixed per processed sample. Running the
   entire core at a multiplied rate consequently changes its physical time
   constants. This is separate from the already-correct generated MPC rate cap.

The next development step should address processing-clock consistency, consistency of the
core response across factors and state handover. Then an adaptive rule needs
new prospective tests, authorized representative audio, concealed listening
trials and actual MPC CPU/deadline measurements before replacing the control.
None of those later qualifications is implied by this study.

## Evidence and sanity checks

[Summary](results/summary.json), [all waveform scores](results/quality.json),
[raw paired timings](results/cpu.json), [build provenance](results/build.json)
and [adapter/transition diagnostics](results/diagnostics.json) retain failures,
hashes, flags, commands and scope. Twelve fixed-8x repeat comparisons are bit
identical across 2,257,200 Float words. The sanitizer-instrumented study adapter
passes 36 schema/control-readback/32-frame-latency cases. Its loaded release
library is not sanitizer-instrumented by that adapter check.

An initial CPU summary aborted because policy metadata overwrote the reserved
candidate timing field. The key was corrected before the retained timing cohort;
no detector, input or acceptance gate changed. Provenance retains both recipe
hashes and identifies the one-line metadata difference. No generated audio or
vendor binaries are committed.

## Reproduce

Install the repository's pinned DSP Lab environment with its analysis extras.
Use the exact SDK and native release library identified in `results/build.json`;
this recipe does not download dependencies or install anything on an MPC.

```sh
python experiments/adaptive-oversampling/run_study.py --phase build \
  --sdk /absolute/mpc-plugin-builder-sdk --plugin /absolute/fatstack.dylib \
  --output /absolute/fresh-study
```

Repeat with `--phase quality`, then `--phase cpu` after all builds/renders have
finished, using the same paths. Run `diagnose.py` with those three path arguments
after timing. `summarize.py /absolute/fresh-study --output /absolute/reports`
combines the scalar reports. CPU repetitions will vary; source/platform fidelity
limits above remain. The policies are experimental host-side automation around
the actual plugin, not a production-integrated automatic-parameter build.
