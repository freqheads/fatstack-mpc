# Wet/dry absolute error accounting

The actual current planned adaptive candidate and its matched fixed candidate
passed all 72 complete stereo preservation screens: four original records,
2×/4×/8× ceilings, 37/511 callbacks and three product-control timelines.
Startup, the original Fat/Color/Gain event, silence and tails remain intact.
Tracing preserves every Float word in 144 comparisons against the unmodified
candidate binaries. No fitted alignment, normalization or gain was used.

For common dry, smoothed Mix M and smoothed Output O timelines, let w be the
wet signal and A the Auto Gain multiplier. The per-sample real-valued bound is:

    abs(y_ref-y_candidate)
      <= O*M*(abs(A_ref)*abs(w_ref-w_candidate)
              + abs(A_ref-A_candidate)*abs(w_candidate))

A separate conservative Float-conversion allowance is retained. There were
zero measured decomposition violations. Product Output is −24..12 dB, Mix is
0..1 and Auto Gain compensation is clamped to 0.0158489319..3.98107171.
Smoothed state stays inside these endpoints under the tested initialization.
The maximum combined wet multiplier is about 15.85; low Mix alone is not an
absolute-error certificate. If route states differ beyond wet/compensation,
the corresponding dry/Mix/Output difference terms are needed too.

The frozen negative controls failed at 6,796 samples when Auto Gain feedback
mismatch was omitted, 1,076,532 samples when Output gain was omitted, and
11,088 samples when current target Mix replaced the actual smoothed Mix.
These are distinct accounting tests on overlapping records, not listening
trials. Peak actual error was 1.2814998626708984e-6. All records stayed below
the prospectively frozen illustrative 1e-4 absolute budget; that budget is
neither a hearing threshold nor an approved product acceptance criterion.

This is a measured decomposition and falsification experiment, not a new
runtime routing certificate. A predictive decision needs independent wet-error,
Auto Gain state-mismatch, wet-amplitude and rounding bounds before choosing a
cheaper route. The current observation that matched adaptive/fixed outputs are
close does not prove a newly omitted route, low-Mix alias masking, transient
transparency, improved quality over 1× or target CPU. No speed, hardware or
listening claim is made. No shared kernel was added; existing DSP Lab provenance
APIs were reused and plugin-specific tracing remains local.

Run with the campaign Python in resources.json:

    python experiments/oversampling-fidelity-round3/agents/030/run.py

`plan.json` freezes the equation, negative controls and illustrative budget.
`result.json` includes commands, hashes, every case, retained negative-control
failures and local dense-record paths under `/private/tmp/fatstack-r3-030`.
