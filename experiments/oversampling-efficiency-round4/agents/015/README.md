# Worker 015: unconditional FIR postgain dispatch

The private DSP Lab proposal groups the two FIR output channels into one block operation and dispatches once between bitwise constant and varying delayed double gain. It always applies the supplied Float postgain multiplication before the delayed double gain. The API accepts no activity flag, so an inactive upstream limiter cannot suppress gain on FIR ringing.

Both contraction-off and compiler-default native probes produced **524,672 exact output words with zero mismatches each**. They cover complete 4,099-frame stereo spans at callback sizes 1/37/128/511, constant and automated gains, signed zeros, subnormals, overflow and nonfinite values. Actual CMSIS filtering of signed impulses through the corrected 8× guardband supplies nonzero tail samples; 16,384 tail observations are retained across the repeated gain/callback cohorts. A wrongly skipped postgain gives 161,676 mismatches; regrouping the Float postgain into the double gain gives 59,580 mismatches. All arrays are in-memory; no audio corpus was created.

The implementation compiles only from `/private/tmp/fatstack-r4-015/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_postgain_block.hpp`; its API contract is in that private source tree's `docs/proposals/fir-postgain-block.md`. Agent copies are snapshots, and `dsp-lab.patch` reconstructs both new files. `LOCK.json` freezes source, input definitions and vendor objects before outputs. Exact commands, scalar outputs and binary hashes are in `runs.json`.

This is a standalone postgain-stage proposal, distinct from worker 014's optional native clipping/postgain block. The gain timeline scan adds work, and the optimizer may already hoist the original fixed gain; **no CPU saving is established**. Whole-wrapper state, live ceiling handover, measured/reported latency, package installation, wheel resources, ARM execution, listening and directional fidelity are unqualified. Existing 8 kHz Color, 44.1 kHz startup and passband limits remain unchanged. The 17 parameter IDs, preset Output trim, production files, shared source trees and device were not changed.

Reproduce from the repository root:

```sh
python3 experiments/oversampling-efficiency-round4/agents/015/run.py
```

There were no failed compile or execution attempts. No jobs remain.
