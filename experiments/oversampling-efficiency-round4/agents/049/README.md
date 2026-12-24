# Worker 049: independent CMSIS stereo block grouping

A private DSP Lab source-tree extension changes execution from channel-major /
block-minor to block-major / channel-minor without changing any per-channel call
length or state. This is distinct from worker 009 input/phase packing and worker
048 scratch layout. The source and API contract are retained with an addition
patch and a source/input/compiler lock.

Both contraction-off and compiler-default callers pass **417,792 exact Float32
word comparisons with zero mismatches each**. Each performs 12,288 vendor calls,
unchanged from the control. Factors/strides 1/2/4/8 and callback counts 1/37/64
(times stride) exercise asymmetric stereo, equal channels then divergence,
startup, reset, silence, tails, signed zeros, subnormals and nonfinite values.
Output FNV-1a digest is `50ec2906985b48dd` for both policies. The compiled vendor
objects are unchanged; only the caller/header policies were rebuilt.

**Single-call concatenation is falsified:** an impulse at the last left sample
produces right output 0.25 where the independent right filter returns zero;
two right words differ. CMSIS accepts one state pointer and cannot combine two
independent channel states through its current FIR call. The safe grouping still
requires two calls per stereo block. No CPU savings are claimed or timed.

Run `python3 experiments/oversampling-efficiency-round4/agents/049/run.py` with a
fresh `/private/tmp/fatstack-r4-049` stage. Exact commands, source/object/binary
hashes and scalar results are in LOCK.json, measurements.json and result.json.
The actual private tree is `/private/tmp/fatstack-r4-049/dsp-lab`; no shared or
production files changed. No jobs remain.

This is a diagnostic 33-tap kernel probe, not a complete plugin or production
filter integration. Postgain, adaptive routing, presets, controls and latency
are not exercised. No hardware, fidelity-over-1x, listening, CPU, package or
production adoption claim follows. Known 8 kHz Color, 44.1 kHz startup and
high-frequency response failures remain open. No audio corpus is retained.
