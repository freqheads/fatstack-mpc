# Sample-clocked hold timeline replication

Existing workers 022, 034 and 033 already implement sample-clocked eligibility.
Their actual private limiter-island headers each match an independently written
per-sample oracle in all 75 tested cases. No replacement controller was added.

The oracle uses plain deques and scans the latest 81 samples rather than sharing
the candidate's monotonic-window or span-planner code. It predicts the requested
route, active route and remaining fade before every output sample. Cases cover
8/44.1/48/96/192 kHz, fixed 1/37 and varying 1..64 sample callbacks, hot onset,
hold-boundary hot/knee interruptions, reset, sample-rate increase, and ceiling
decrease. The hot onset also exercises immediate safety upshift while a fade
is finishing. A separate asymmetric impulse verifies exact 32-frame base-route
latency after reset in every case. Existing histories and FIR processing run;
no history optimization is introduced.

The old guardband chunk-based controller fails 19 of 75 cases, totaling 10,091
mismatched frame states. At 8 kHz with 37-sample callbacks, its first transition
is at zero-based frame 1998; the oracle remains high at that frame and becomes
eligible at frame 1999. This negative control retains the original quantization
witness. Other cases include future-in-chunk hazard effects; the counts are
not exclusively downshift errors.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/023/run.py
```

The runner compiles four trace-instrumented private headers and links existing
CMSIS objects with the original arithmetic flags. It uses existing DSP Lab
provenance and kernels. This plugin-specific test adds no reusable mechanism,
so no new DSP Lab API or shared patch is needed. Sources and binaries are hashed
in `result.json`; disposable binaries stay in `/private/tmp/fatstack-r3-023`.

This is controller timeline replication and a base-route latency check. It does
not establish complete-plugin fidelity, numerical equality of batched audio,
CPU performance, listening acceptance or hardware behavior. Only ceiling 8x
and its tested decrease to 2x are covered; there is no exhaustive ceiling,
nonfinite-input or arbitrary event proof.
