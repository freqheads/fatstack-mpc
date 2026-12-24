# Worker 018: constrained compensated equal-ripple pair

This private filter-response redesign changes both filter objectives: a linear
program minimizes worst weighted ripple, with unity DC and zero second/fourth
centered moments in both filters. Interpolation also has flat DC at every phase;
decimation targets the inverse interpolator response. Pair delay remains 32 base
frames. This is distinct from worker 013's decimator-only least-squares moment
fit and worker 006's nonlinear product fit.

The frozen PLAN is an engineering hypothesis, not an approved fidelity or hearing
threshold. Primary guardband edges are fixed normalized 20/48 and 28/48; the lower
edge is 18.375 kHz at 44.1 kHz. The old full-band objective and old stopband from
24 kHz at 48 kHz remain explicit falsification controls, with all failures in
result.json. No claims rely on renaming those failures.

Run the command in result.json using the private staged DSP Lab tree. Dense
coefficients and complete stereo startup/events/silence/tail records stay in
/private/tmp/fatstack-r3-018. The retained patch adds a generic explicit-input
API, its documentation and behavioral tests; it changes no shared checkout.

Quantization is actual Float32 coefficients, subsequently applied through
Float64 scipy upfirdn. These are fixed-knee clipper projections, not production
Float32/FMA execution or the full upstream compressor. The longer references
retain analytical alignment and raw metrics; no fitted gain/delay, normalization
or trimming is used. A separate harmonic diagnostic uses a declared stationary
window and is not substituted for complete-record metrics.

The initial arbitrary-target behavioral test exposed a SciPy HiGHS presolve
failure (Status 0: Not Set). Disabling presolve resolves the test; no acceptance
gate changed. design-with-presolve.json retains all three original design
results, and the full campaign is rerun using the corrected solver API. The
original contract failure is also recorded in result.json.

No full DSP Lab package suite/build, plugin integration, CPU measurement,
listening, MPC execution, production/pin edits or promotion is claimed.
