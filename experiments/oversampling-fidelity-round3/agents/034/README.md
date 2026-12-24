# Worker 034: causal event-span batching

The actual private full-plugin build groups worker 022's one-frame rendering
into unchanged-request spans of at most 64 frames. Copied existing monotonic
windows find the next request event; the real windows then consume every frame.
Spans stop at hold eligibility, safety request changes and an existing fade's
completion. Safety warm-up precedes history writes. The 128-frame ring retains
the preceding 64 frames for replay and the 32-frame output metadata delay while
at most 64 current frames are written. A newly started fade lasts 512 frames.
This plugin-specific controller reuses 022's private DSP Lab window; it adds no
generic infrastructure or installed shared API.

All nine retained 027 future-onset witnesses have zero differences before input
onset, including the original block-128/onset-15039 witness that previously
changed output 63 frames early with peak 0.0102014244. All nine batching-versus-022
prefix and complete-record differences are also zero. Twelve original-workload
comparisons against actual 022, across fixed 37/128 and varying 1–127 callbacks,
are byte-identical. These are observations, not a universal causal proof.

The 18 full-engine fixed-8 screens retain six failures; this changes execution
grouping rather than qualifying the filter design. Four retained clipper-only
reference improvements do not qualify upstream compressor aliasing. No timing,
hardware, listening, legacy compatibility rerun or promotion is claimed.
Per-frame controller equivalence is by construction; no internal-state trace
instrumentation was added. Unmeasured costs include copying the detector
windows and scanning each span twice. Root must measure the complete candidate
serially before any speed claim.

Run from the repository root:

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/034/run.py
```

`result.json` retains commands, source/dependency/binary/input hashes, full
failures and metrics. Dense complete stereo records and witnesses remain in
`/private/tmp/fatstack-r3-034/prefix-witnesses.npz`. The private generic window
contract, patch and brute-force oracle remain the unchanged worker 022 records.
