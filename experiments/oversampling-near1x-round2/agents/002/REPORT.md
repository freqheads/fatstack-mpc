# Nonlinear-residual oversampling

**Reject the plain residual route as a general replacement with the current
filters.** It restores the intended linear bandwidth but can leave high-frequency
inputs effectively unclipped. It also still runs both high-rate FIR chains;
there is no measured CPU benefit.

The declared changed target is `x[n-32] + D(clip(Float(U(x))) - Float(U(x)))`.
This uses the actual shared tanh clipper and CMSIS FIRs in a private full
Fatstack wrapper. It is not the previous antiderivative divided-difference
proposal: there is no half-sample ADAA correction or opposite-endpoint integral.
The 32-frame delayed raw input replaces the old filtered linear component.

Six quiet full-record tests pass against actual original 1× output, including
20 kHz and 22.5 kHz. None of the sixteen full-record comparisons pass the
unchanged old-8× screens; those failures are retained. Eight pass against a
128× version of the *same residual topology*, which still shares filter bias.

The decisive counterexample is a 22.5 kHz, amplitude-1.5 sinusoid at a stationary
0.7 knee. Interpolation attenuates it below the knee, so the nonlinear correction
is zero at factors 2, 8 and 128. The delayed raw amplitude remains 1.5; the
independent ideal bandlimited clipper's fundamental is 1.154958. Increasing the
factor does not repair this filter-induced missed clipping. In the full wrapper,
alternating input produces a peak of **12.538** after the existing core's gain.

At 11.684 kHz, residual 8× has approximately −91.07 dBFS nonfundamental energy,
essentially the same as original 8×. Restoring the linear component does not
provide a separate alias-reduction win. The analytic comparison also exposes
the shared reference's amplitude bias rather than declaring convergence ideal.

Private runnable artifacts are `/private/tmp/fatstack-r2-002/manual.dylib` and
`auto.dylib`; `reference128.dylib` and `diagnostic.dylib` are measurement-only.
`run.py`, the three patches and `result.json` retain commands, hashes, full scores
and the separate steady diagnostic. No production source, SDK, pin or shared
checkout was changed. No CPU, MPC or listening measurement was made. The old
auto controller and legacy-state integration were not extended by this worker.
