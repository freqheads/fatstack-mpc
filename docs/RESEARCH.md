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
