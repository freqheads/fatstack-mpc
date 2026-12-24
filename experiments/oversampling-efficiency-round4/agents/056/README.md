# Worker 056: chronological prefix masks

Private DSP Lab extension adds a 64-observation unsafe mask and earliest event
while advancing every observation in order. It composes worker 006's lived
extrema mechanism rather than repeating that optimization. Worker 038's permit
cache does not supply per-sample causal masks. The root pooled-budget failure
is retained as a negative: future hot samples wrongly permit 63 earlier frames
under a span-relative allowance; own-window decisions reject the first at zero.

Run `python3 experiments/oversampling-efficiency-round4/agents/056/run.py` from
the repository root with a fresh `/private/tmp/fatstack-r4-056` stage. It copies
the actual corrected baseline DSP Lab source, adds header/API contract, and
compiles both numerical policies. The reproducible `dsp-lab.patch` includes
the reused 006 extension. Baseline temporary source availability is required.

Each policy passes 8,192 chronological observations, 8,320 prefix truncations
and 8,320 future-hot perturbations with zero decision mismatches. Every batch
contains 64 pending observations; commits do not advance during mask creation.
Capacity rejection occurs before callback mutation. This is not an audio,
CPU, fidelity or hardware claim; the callback must itself remain causal.
Production, pins and known fidelity failures are unchanged. No jobs remain.
