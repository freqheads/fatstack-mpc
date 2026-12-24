# Worker 073: independent residual-delta falsification

The existing root-v2 candidate fails 20 of 32 complete stereo regression
records. All 12 quiet records pass; every hot bass, high-tone, two-tone,
noise and alternating record fails at both selected 4x/8x and callbacks
37/511. The worst residual peak is -9.00161 dBFS (hot noise, selected 4x).
The largest observed candidate output magnitude is 1.45043. No acceptance
threshold was changed.

The tested root formula is `clip2(x) + (g_ceiling - g_2) * x`, with `g` the
actual up/down linear impulse response. Algebraically its difference from
the ceiling result is the difference between the two nonlinear residuals:
`D2(clip(U2 x)-U2 x) - Dc(clip(Uc x)-Uc x)`. Linear compensation cannot
remove that term. Passing quiet records supports the bounded linear repair;
it does not establish nonlinear preservation or independent fidelity.

This probe evaluates the built artifact in
`/private/tmp/fatstack-r3-corrected-residual-v2/auto.dylib` directly. It does
not implement, rebuild or alter the correction. The reference is the current
uniform kernel wrapper with fixed selected factor. All eight inputs exactly
match the prior round's worker 002 hashes, including 36,000 frames at 48 kHz,
asymmetric stereo, startup and silence/tail. Comparisons are raw and unfitted.

Run from repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/073/run.py
```

`result.json` retains every metric and failure, input/output hashes, source,
host, candidate, reference and staged shared-header hashes. Raw Float32 inputs
and outputs are local under `/private/tmp/fatstack-r3-073`. Existing DSP Lab
signals, workspace, provenance, host transport and comparison APIs are reused.
The first launch had a one-second command timeout and was terminated; the
complete rerun finished normally and produced the reported 32 records.

This is a same-factor preservation falsification, not an ideal-fidelity,
CPU, listening or hardware result. It is restricted to native 48 kHz static
controls and fresh host processes, without automation or ceiling handovers.
It does not reject subsequent same-factor sparse residual mechanisms, whose
nonlinear paths differ from the root-v2 two-times substitution. No production,
shared source, pins or devices were changed.
