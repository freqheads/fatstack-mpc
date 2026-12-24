# A conditional reference with a fixed response

This reference passes the declared support/rate engineering checks on five
retained complete observer streams. The actual adaptive 8×-ceiling wrapper then
improves whole-record RMS error over released 1× on all four held-control inputs.
This is evidence of improvement in the limiter-island topology, not an ideal
high-rate reference for the entire plugin or a listening acceptance result.

## What changed in the reference

The previous Blackman window changed its width with filter length. This version
uses a sinc lowpass at 0.49 base-rate cycles/sample multiplied by a Gaussian
with a fixed 32-base-frame standard deviation. Increasing support truncates
more of the same intended kernel instead of changing the window width. Shared
DSP Lab FIR and Double softClip perform the C++ processing. Captured Float
knees are interpolated at the source-derived phase, and existing Float postgain
and output conversion remain explicit.

This changes the reference policy, not the candidate or its acceptance gates.
It specifies a useful near-Nyquist taper; it does not establish that this taper
is the universally preferred audible response. Earlier failed references and
their results remain unchanged.

## Qualification and independent verification

| Check | Result |
| --- | --- |
| Support 512→1024 at 32× | 5/5 engineering screens pass |
| Rate 32×→64× at support 512 | 5/5 pass |
| Identity/half/mute/extra-frame controls | All 20 expected outcomes |
| Independent SciPy 64× vs C++64× | 5/5 complete outputs word-exact |
| Independent SciPy 64×→128× | 5/5 engineering screens pass |

The earlier 16×→32× automated check remains a failure; it was not discarded or
relabeled. At 64×→128×, driven-transient RMS/peak differences are−110.014/−68.575
dBFS; the automated case is−100.254/−62.276 dBFS. Tiny nonzero differences can
hit the metric's−240 dBFS reporting floor; raw unequal-word counts remain in the
records. A floor is not exact equality.

The independent implementation uses SciPy's existing upfirdn and an explicit
Double knee equation. It tests traversal, delay, interpolation and numerical
implementation against the shared C++ kernel. Both use the same declared
filter design, so agreement is not independent evidence that its response is
perceptually ideal.

## Actual wrapper comparisons

The actual extended input is recaptured through the upstream core; every
original capture prefix is exact. Released 1× and both current 1× controls also
match the complete observed core with its declared 32-frame delay, word for word.
Auto Gain is off, Mix is 100%, Output is 0 dB, callbacks are 128 at 48 kHz. References
include actual upstream tails plus an explicitly declared zero-preclip FIR drain.
Candidate/reference delay difference 480 is supplied analytically, with no
fitted gain, alignment, normalization or original-input trimming.

| Input | Adaptive 8×-ceiling RMS error improvement over released 1× |
| --- | ---: |
| Quiet bass | 1.380 dB |
| Driven transients | 7.261 dB |
| Quiet to hot | 5.145 dB |
| Silence/wake | 1.822 dB |

These are residual-error reductions, not loudness boosts or sonic-similarity
percentages. The candidate still differs substantially from this reference on
driven inputs: its errors are−34.255 dBFS RMS/−7.004 dBFS peak for transients and
−30.509 dBFS RMS/−9.818 dBFS peak for quiet-to-hot. They fail the strict matching
screen. Improvement over 1× is a distinct claim from matching a high-rate oracle.
All factors, raw latency-mismatched diagnostics and adverse metrics are retained.

## Evidence

[Plan](PLAN.json), [reference](reference.cpp), [runner](run.py),
[results](result.json), [independent plan](independent-plan.json),
[independent runner](independent.py) and [independent results](independent-result.json).
No audio/dense arrays were retained. No CPU, ARM execution, MPC, installation,
restart or listening evidence is claimed here.
