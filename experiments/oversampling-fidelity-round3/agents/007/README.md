# Worker 007: fused-only bounded FIR correction

The frozen target in PLAN.json intentionally changes the fused linear response.
The 65-tap Float32 symmetric FIR reaches about 0.0159 dB maximum passband error
through 20 kHz at 48 kHz, with 32-frame delay, approximately 1.872 coefficient L1
headroom and 1.00060 peak frequency gain. The original response loses about
1.162 dB at the passband edge. Phase error is below 2e-14 radians in the grid.
These are design measurements, not subjective acceptance.

The proposal is rejected as a drop-in adaptive replacement: leaving the
nonlinear path unchanged creates a route mismatch. Signed impulse mismatch is
about 0.00721 peak; the 0.1-amplitude 20 kHz finite tone reaches 0.01439. The
whole native wrapper confirms -37.15 dBFS peak and about -50.64 dBFS RMS
residual versus unchanged adaptive/fixed8, failing all four original engineering
screens at 37/128 callbacks. This is an intentional target change failing route
compatibility, rather than an arithmetic preservation regression.

The generic offline symmetric correction API, behavioral contract and documentation
are in dsp-lab.patch, staged privately under /private/tmp/fatstack-r3-007/dsp-lab.
Only the fused coefficient vector changes in candidate.patch; nonlinear filter,
clipper, knee, control and routing code remain unchanged. Coefficients and binary
stay in the private scratch directory. All dense records are disposable numeric
probes; no music was generated. No CPU clocks were used.

Run with `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/007/run.py` from the repository root. It requires the retained private stage, canonical worker001 headers and matched worker004 native artifacts. result.json records exact commands, hashes, metrics and every gate failure. build.json retains compiler diagnostics. The first launch's private-module import failure and resolution are also retained in result.json. Repeating the run restores the original worker004 LimiterIsland source before applying coefficients.

There is no independent nonlinear quality-over1x proof, hardware/listening result,
performance claim, release, production change or pin update. Flattening only a
safe linear route does not solve the nonlinear filter bias or aliasing objective.
