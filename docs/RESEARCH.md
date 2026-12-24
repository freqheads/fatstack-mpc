# How close is Fatstack to Sausage Fattener?

Fatstack is very close sonically to Sausage Fattener. The final matching campaign
reproduced every Float sample in its 285 native regression recordings and 81
actual Mac VST3 recordings, covering Color, Gain, startup, automation, silence,
wake and host lifecycle behavior.

![Fatstack and Sausage Fattener: all tested native and Mac VST3 recordings match sample for sample](images/closeness-summary.png)

These are measured recording comparisons, not an estimated percentage of sonic
similarity. The panels overlap and must not be added as independent examples.
They support the closeness claim under the tested conditions, rather than an
exhaustive claim about every signal, setting, host or processor architecture.

## What the measurements establish

| Panel | Complete recordings matching sample for sample | Unequal Float values |
| --- | ---: | ---: |
| Native regression: broad, Color and Gain | 285 / 285 | 0 of 328,046,308 |
| Actual built Mac VST3 | 81 / 81 | 0 of 77,206,994 |
| Additional saved holdouts | 26 / 27 | 614,350 in one stress recording |

Scoring retains both channels, startup, parameter changes, silence and tails.
The comparisons do not align waveforms, fit output gain or delay, normalize,
remove DC, or discard difficult samples. Exactness includes Float bit patterns
and signed zero. Counts refer to the qualified source and artifacts in the
[complete matching report](../measurements/binary100-refinement-2026-12-18/README.md).

## What remains different or unverified

One 384 kHz stress recording produces NaNs in the reference while Fatstack stays
finite. It remains a whole-record failure; its peak/RMS error is undefined, not
zero. The final VST3 tests ran on the local Mac. ARM builds and MPC functional
checks do not establish reference sample equality on MPC hardware. An earlier
cross-architecture study also found different Float results between Apple
Silicon and Intel; universal binaries alone do not promise identical arithmetic.

The raw desktop core reports zero latency. The MPC wrapper has its declared
32-frame delay and adds Mix, Auto Gain, Output and optional oversampling; the
raw matching result does not claim reference identity for every wrapper setting.
No controlled listening study establishing universal indistinguishability is
recorded. The 1.1 release was separately user-verified on MPC XL (Gen2); Gen1 and
a measured hardware CPU benchmark remain unverified.

## Adaptive oversampling research

The [fourth oversampling study](../experiments/oversampling-efficiency-round4/README.md)
fixes a tested mismatch when an experimental adaptive path returns to native
processing in a tail. Its two candidates pass their fresh fixed-path screens,
but driven 8× still costs about twice released 1× in native Mac measurements.
The general fidelity/CPU objective remains open; neither candidate changes the
released plugin or its defaults. These oversampling experiments are separate
from the sample-exact reference-matching panels above.

## What made the difference

Early versions had substantial level and waveform errors. Correcting the
signal path and Gain range helped, but arithmetic and state handling mattered
as much as steady-state response. The final work preserves Float rounding,
explicit fused operations, per-stage sleeping-control clocks, Color update
ordering, and host reset/resource behavior. Saved-state migration preserves
legacy plain-value Gain levels; old normalized automation outside the center
still needs review. [Release notes](../RELEASE_NOTES.md) explain the fixes by version.

Many plausible alternatives failed: coefficient precision changes, replacement
filter topologies, detector laws and off-rate fits often improved a few cases
while regressing others. The [study index](../measurements/INDEX.md) keeps those
decisions visible so future work can build on them.

## Read the evidence

- [Final matching campaign, including the retained stress failure](../measurements/binary100-refinement-2026-12-18/README.md)
- [Release-specific validation and MPC XL verification](../measurements/releases/1.1.0/README.md)
- [All measurement campaigns and experimental branches](../measurements/INDEX.md)
- [How to run a comparison](COMPARISON.md)

Historical reports are snapshots, not current release descriptions. Some local
captures and build products were deleted during requested cleanup; a stored
hash identifies old bytes but cannot recreate them. The archive distinguishes
retained evidence from the [earlier local-only lifecycle round](../measurements/session-history/2026-12-17-lifecycle.md),
whose original report and registry are absent from this checkout.

## Adaptive oversampling qualification follow-up

The [promotion checks](../experiments/oversampling-promotion-checks/README.md)
have a converged conditional limiter reference, independently reproduced with
SciPy. The current adaptive 8×-ceiling candidate reduces whole-record error versus
released 1× on the tested original and rate/Color-event inputs. This demonstrates
a limiter-path improvement, not full-chain ideal quality or inaudibility.

An actual MPC exit crash was traced to missing ELF shared-library finalization
and repaired in shared DSP Lab build support without changing the audio objects.
The complete standalone rerun passes 160 renders and 72 functional checks. Across
64 CPU comparisons, adaptive 8× costs 1.58–2.03× released 1× on the MPC XL, close
to the user's accepted first-pass budget. The measured upper endpoint of
2.03× is explicitly accepted by the user; CPU cost no longer blocks promotion. Closer to 1× remains the
goal: controller overhead makes it 18–23% slower than the current fixed 8× graph
on active inputs, although it saves 5–8% on silence/wake.

Production and the installed plugin remain unchanged. Wanted response/startup
behavior, state/failure recovery, shared dependency publication and in-app
functional/listening acceptance remain open. The
[recovery and benchmark report](../experiments/oversampling-promotion-checks/arm64-recovery/README.md)
retains the original failure, actual fix controls, paired timings and verified
temporary-file cleanup. No app restart or release was performed.

The next [controller-overhead study](../experiments/oversampling-controller-overhead/README.md)
tests an eligibility-first check without changing detector history or decisions.
It preserves 384 native audio/routing comparisons and 256 MPC renders exactly.
A 48 kHz CPU pilot finds small savings (about 0.2–1.3% on three profiles), with
quiet bass effectively unchanged. It does not resolve the larger controller
overhead or change production defaults.

A direct [4×-ceiling MPC study](../experiments/oversampling-fourfold-cost/README.md)
measures 1.42–1.73× released-1× CPU, or 42–73% extra. Compared directly with
the same adaptive candidate at an 8× ceiling, 4× saves 12–14% on driven/quiet-to-hot
material, 26–29% on quiet bass and about 6% on silence/wake. This gives 4× a real
performance benefit. No boolean UI is implemented: automatic selection between
intermediate factors needs separate validation. The user explicitly waives old
oversampling-setting compatibility for this specific redesign.


## Current source integration

Normal MPC builds now select the measured support-hold/eligibility-first adaptive
candidate. New instances and every factory preset still start at 1×. Selecting
2×/4×/8× enables adaptation with that ceiling, preserving the 17 controls and
32-frame latency. The published 1.3.0 artifact and installed plugin are unchanged.
The earlier studies above retain their acquisition-time production status.

See [the integration checks](validation/adaptive-defaults.json). Enabling this
source-build profile does not resolve the documented 44.1 kHz passband/startup,
failure recovery, ARM32 runtime or in-app listening/loaded-project qualification
limits. Do not describe it as universally inaudible or device-verified.
