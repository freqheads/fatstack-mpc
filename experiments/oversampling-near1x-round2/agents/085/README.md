# Actual limiter-stream qualification

Run with the campaign's pinned interpreter:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/085/run.py
```

This compiles a thin Fatstack-specific observer of the unchanged worker001
core, using the actual SDK. It adds no reusable mechanism: shared DSP Lab
signals, metrics, provenance and FIR reference APIs remain authoritative.
The four CPU fixture recipes and controls are unchanged. Captures stay local
under `/private/tmp/fatstack-r2-085/`; hashes and scalar results are retained.

Each `*-capture.npy` is Float64 `[frames,8]`: limiter input L/R, Float knee,
output gain, Float core output L/R, limiter-active and post-stage-active.
`automated-capture.npy` uses busy-transient input, with separate declared
Fatness/Color/Gain events at frames 25600 and 51200. Those additional controls
are not the unchanged CPU cohort. Output gain is unity here; changing core
Gain changes the upstream signal, which is captured.

The exact primitive reconstruction and exact SDK-wrapper1x comparison establish
observer relevance on these four complete records. The wrapper comparison
applies the declared 32-frame delay, with no fitted alignment. Long-reference
32x/64x convergence and dynamic metadata remain bounded diagnostics, not an
ideal reference proof. The long reference delays 128 frames; raw uncompensated
scores and separately zero-padded analytical comparisons are both retained.
Compared with product delay32, the analytical difference is96 frames.

Do not infer complete-plugin fidelity, removed upstream compressor alias,
near-Nyquist transparency, CPU savings, listening acceptance or actual MPC
qualification. The measured near-Nyquist attenuation is retained explicitly.
