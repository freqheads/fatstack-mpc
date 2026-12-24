# Worker 072: changed delay-budgeted ADAA falsification

The experiment replaces the old odd/odd FIR pair with a 65/64-tap pair.
At 2x, the linearized delay is now exactly 32 base frames analytically:
16 + 15.75 + .25. A second version folds a prospective bounded inverse-cosine
ADAA correction into the even-length decimator. It does not fit measured delay,
gain, or trim records. The isolated generic helper is reused from the earlier
private proposal; its owning consumer topology is the changed mechanism.

Run `/private/tmp/fatstack-1.3-release-venv/bin/python run.py` from any directory.
It stages sources privately and builds a native correctness library. No timing
is collected. The tiny disposable numeric records use DSP Lab audio_workspace;
input and record hashes are retained in result.json. The runner contains exact
signal definitions for regeneration. Source, binary, reference and shared header
hashes identify the measured build.

Both versions fail the prospectively stated engineering screens. Correction
improves the 10 kHz gain from -0.475 to +0.00059 dB, but 20 kHz remains -1.780 dB.
The three finite-window projections have small residual phase estimates, rather
than a fitted delay; analytic symmetry establishes the declared linearized delay.
The correction improves hot two-tone error by 14.92 dB against base-rate clipping,
but makes linear 20 kHz error 28.14 dB worse and impulse error 1.46 dB worse.
All ten whole-record residuals fail -80 dBFS. Three additional linear response
checks fail, for thirteen retained failures. These are engineering gates, not
approved listening thresholds. Output peaks can exceed one after reconstruction.

The actual reusable softClip header is used at fallback endpoints. Its Float
finiteSaturate/clamp/FMA behavior and quantized plateau are not the exact real
primitive; huge and nonfinite semantic equivalence is not claimed. Static-knee
and switched-knee probes establish finite output, without qualifying automation,
MAX handover or primitive cancellation. Numerical reference64/128 convergence
is retained separately. This is constant-knee clipper evidence, not a complete
compressor/plugin comparison or product acceptance. No speed, MPC or listening
claim is supported. Production and pins are unchanged.
