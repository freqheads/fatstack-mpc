# Worker 069: nonzero near-knee metadata sensitivity

The frozen fixtures expose metadata errors hidden by worker 068's weak witness.
At 48 kHz, left/right input is +0.95/−0.99 between frames 128 and 1535;
all startup and 512 final zero frames remain. Knees span the actual .9–1 range.
These deliberately abrupt knee fixtures stress the clipper contract; they are
not a claim that the smoothed Color control produces those trajectories.

The current limiter linearly interpolates knee[t−16] to knee[t−15] within each
high-rate group; interpolation and decimation each delay 16 base frames.
For the longer support-128 reference, source-time association independently
specifies K(n+p/f−64), with linear knot interpolation and individually clamped
startup indices. Downsampling adds another 64 frames. Compiled high-rate knee
traces match an independent NumPy piecewise-linear evaluation word-for-word
for all four fixtures (131072 values per fixture). This checks metadata
association, not independent soft-clip arithmetic.

All 12 dynamic negatives fail the unchanged engineering screen: holding knees,
omitting their upsampling delay, shifting by 17 frames, or reversing phase.
Residual RMS spans −63.02 to −44.28 dBFS. The shifted-17 negatives specifically
produce −46.95, −44.57 and −45.28 dBFS for ramp, step and phase fixtures, versus
worker 068's insensitive −102 dBFS witness. Constant-knee controls are identical
and intentionally do not establish phase sensitivity.

Separately, all four 64×/128× comparisons pass; worst RMS is −135.04 dBFS and
worst peak −103.43 dBFS. Shared FIR/Float softClip remain common dependencies;
this bounded self-convergence does not prove ideal passband, alias suppression
or whole-compressor fidelity. Raw base-clip comparisons and analytically
delayed comparisons both fail and remain in result.json; neither is evidence
that one graph sounds better. No phase fit, normalization or trimming occurs.

Run from the repository:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/069/run.py
```

The script uses installed DSP Lab provenance/workspace and the existing shared
FIR/dynamics APIs; it stages only its plugin-specific fixture/reference adapter.
Dense records and compiled artifacts are in `/private/tmp/fatstack-r3-069`.
No source outside worker 069 was modified. No CPU, hardware, listening,
production readiness or universal-oracle claim is made.
