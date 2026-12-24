# Color-dependent knee slew: private permit experiment

This experiment asks whether a lower knee bound derived from actual Color
history can safely permit the established linear route. It changes only the
private worker045 permit, keeping worker033's causal observation/fallback.
It does not offer a new general sliding-window implementation or a shared API.
Existing private DSP Lab monotonic windows, fused smoothing, elapsed decay,
workspace and provenance are reused.

The actual target is `float(.9f + .1f * normalizedColor)`. The observed knee is
the smoothed state, with an elapsed-decay catch-up on wake. The oversampled
clipper uses the original double interpolation expression between knee samples
at offsets −16 and −15, then converts each phase result to float. Current
Color alone therefore does not specify the relevant clipping threshold.

For past80 plus the next `count <= 64` available frames, let `S` be the maximum
absolute adjacent difference of the actual float knee values, and let `J` be
the number of adjacent intervals, `80 + count - 1`. The proposed lower bound is
`max(double(.9f), nextafter(double(lastKnee) - J*S, -infinity))`. Triangle
inequality puts it below every endpoint. Convex phase interpolation stays
between those endpoints; the probe also checks the actual float expression.
The conservative .9f floor is valid only when every inspected knee is finite
and lies in [.9f,1f]. Otherwise the candidate declines the permit.

The signal peak is the joint maximum of both channels over the same complete
history/span. Eligibility retains045's completed hold, settled native route,
no fade, no pending observation, matching ceiling and established history.
Only `peak * existingInterpolationL1 < .98 * lowerKnee` grants a permit.
Declining it falls back to the unchanged causal path. The span's available
future samples can only allow the existing route to continue; they do not
initiate a downshift. The .98 factor and existing controller thresholds are
unchanged.

The implementation deliberately scans actual adjacent knee values to establish
the bound. This is a correctness and falsification experiment, not evidence of
lower computational cost. A cheaper cached summary would need its own exact
history/reset/cadence contract and qualification. Color's mathematical range
alone yields only the global .9f floor; tighter prediction cannot omit
automation, elapsed wake or the actual signal bound.

Run with the resources.json Python interpreter:

```
python experiments/oversampling-fidelity-round3/agents/028/run.py
```

`PLAN.json` freezes the bounds, cohorts, acceptance and negative controls before
execution. `probe.cpp` runs actual private033,045 and028 limiter-island code
with production floating-point flags, actual CMSIS objects and existing shared
runtime code. Every rate has120 seconds of original stereo numerical input,
callbacks1/37/64, automation, silence/wake,45/90-second reset events, and2/4/8
ceilings. No trimming, fitted alignment, normalization or gain compensation is
applied. Full raw output records are compared word by word before shared
`audio_workspace()` removes the disposable dense records; hashes remain.

The source cadence is explicitly prescribed by this fixture. It is not a
complete Fatstack wrapper/control/gating oracle. The bound audit checks every
supplied history/span; the real permit additionally has eligibility conditions.
False permits from intentionally incomplete bounds are numerical witnesses,
not listening judgments. There is no upstream-compressor fidelity,
quality-over1x, CPU, hardware or production-readiness claim.

`result.json` contains actual outcomes, full failures, commands, source and
binary hashes, input fingerprints and output hashes. Dense vectors and
executables remain private or are discarded. `color-slew.patch` applies only to
the worker045 private plugin policy. There are no production, pin, SDK or
shared-checkout edits.

The completed probe retains46,572,000 frames per implementation with zero raw
output-word differences to033/045, zero false candidate permits and zero
per-phase lower-bound violations. Actual028 certified spans covered1,718,715
frames, compared with045's1,719,476. The bound is slightly more conservative;
no efficiency benefit is demonstrated. Current-knee-only produced4,276 false
permits, Color-only114,252 and omitted-signal-history97,448. Ordinary one-step
slew bounds failed40 wake events; the largest actual knee jump was about.1.
First witnesses are retained in each rate record.

At96/192kHz the prescribed ceiling changes reset the250ms hold too often for
either045 or028 to reach an eligible fast span. The lower-bound and phase
audits still exercise those rates; actual fast-path output preservation in
this cohort is demonstrated at8/44.1/48kHz only. The report retains this gap.
