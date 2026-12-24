# Retained nonlinear phase contributions

Measured isolated native Apple ARM64 prototype; no full-wrapper integration.
36/36 complete-record engineering screens pass, worst residual peak −89.66 dBFS.
The blind phase-drop negative control passes only 12/36. No observed primitive
or propagated output-bound violation occurs on the retained records.

The declared real-arithmetic bound is rigorous for the supplied odd shifted/scaled
tanh law. With z>=0, tanh(z)<=z and z−tanh(z)<=z^3/3 (integrate tanh²(z)<=z²).
For each decimator residue class p, summing absolute coefficients gives Lp.
Allowing skipped nonlinear residuals at most epsilon/(factor*gain*Lp) yields
an output error at most epsilon. Startup/tails are covered by zero initial
history and complete absolute-FIR propagation. Phase matching uses −j mod F,
where j is the high-rate sample index. No sample lookahead is required.

This is deliberately not a universal Float/libm certificate. The numerical
adapter adds a checked-but-not-formally-proven 2e−7 primitive allowance and an
IEEE ordered-MAC gamma bound with finite clipped-output assumptions. A proof
for the actual production libm, denormals, rounding environment and every finite
input remains absent. The generic API makes this allowance explicit.

1,058,849/1,376,256 nonlinear evaluations were eligible to skip (76.94%). This
includes startup/tails, identity input ranges and the current filter's strong
near-Nyquist attenuation: alternating input's 99.94% skip rate is not evidence
of alias fidelity. Hot 20 kHz and hot 997 Hz records skip 37.13%/37.51% overall,
including silence. All interpolation, decimation, eligibility and history work
still runs. Skip counts do not establish CPU savings.

Only generic contracts (100,001 real-domain samples plus directed rejections)
were run with ASan/UBSan; the dynamic-library render is a normal strict-FP build.
Existing private001 Float32 FIR API and pinned DSP Lab signals/metrics/provenance
are reused. New generic gate/API/contracts are in the retained private DSP Lab
patch. Reproduce using the interpreter in resources.json and run.py.

No independent reference-fidelity, dynamic knee/trim, actual stereo/full-SDK,
legacy state, MPC execution, listening or CPU qualification is claimed. Prior
exact-zero tap/phase skipping did not find meaningful exact zeros; this is an
explicit approximate residual contribution budget instead, with its failures
and limits retained.
