# Worker019 topology and reused shared contracts

`residual(const float* input, float* output, int frames, float knee, float stats[2])`
is a diagnostic Fatstack clipper adapter, not a product callback. Input/output
must be disjoint, finite Float arrays; frames nonnegative; knee in [0,1]. Setup
allocates and resets each call, so it is not a CPU measurement adapter. Stats
report clipped high-rate sample count and maximum interpolated magnitude.
`base(...)` evaluates the actual shared Float/FMA softClip law without delay.

All generic FIR/polyphase processing is reused from worker001's private DSP Lab
`runtime_fir_f32.hpp`, with its unchanged API, arithmetic, tests and patch. Run
worker001's reconstruction recipe first. No new generic block or API is created
here; the 65-tap halfband coefficient design and residual topology are specific
experimental Fatstack composition. Strict contraction-off compiler policy is
retained. Product candidate latency target is 32 frames; this isolated adapter
is not SDK/control/state/ceiling qualified. The 128-frame reference is padded
analytically by 96 frames for candidate comparisons and 128 for base1. Complete
raw uncompensated comparisons remain in the report.

`run.py` uses DSP Lab signals, provenance and the maintained Fatstack score
adapter. Synthetic probes are nonmusical numeric diagnostics. The second
steady noncarrier metric includes intended nonlinear products and is not a
pure alias metric or listening threshold. No CPU, hardware or listening claim.
