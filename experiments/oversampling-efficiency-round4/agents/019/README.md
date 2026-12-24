# Worker 019: copy unequal live FIR history

The private DSP Lab derivative adds `copySignalHistoryDirtyFrom`: it compares the live `numTaps-1` history prefix by exact Float words and copies contiguous unequal runs. Existing full-state copying stays available. It never assumes the most recent input block is the entire required history.

Both header compiler policies passed 39,325 assertions and 24,900 next-output word comparisons, with zero failures, using the actual retained CMSIS Float FIR and decimator objects. The bounded matrix covers 9/33/129 taps, strides 1/2/4/8, six callback lengths multiplied by stride, divergent source/destination histories, 72 resets and silence/signed-zero tails. The intentionally unsafe one-word copy changed 10,258 outputs, demonstrating that short input blocks do not justify copying only that many history cells.

The derivative copied 60,146 Float words instead of 691,200 full allocated-state words and made 67,251 comparison attempts. These are source counters, not CPU or instruction measurements. It still scans history and coefficients and may copy the full live prefix after divergence. No full-plugin benefit is established.

The source proof was initially missing because the shared sparse CMSIS tree lacks Float32 sources. `SOURCE-PROOF.json` records the subsequently located original build tree, hashes matching the vendor object build record, and native NEON lines that append at `numTaps-1` and carry exactly that prefix. This supplemental source evidence refines the original locked contract without rewriting it. Padding, MVE/other objects, nonfinite propagation, Polyphase composition, complete wrapper/state transitions, wheel packaging and actual ARM execution need separate checks. Existing 8 kHz Color and 44.1 kHz startup/passband failures are unchanged. No latency, gain, controls or production source changed.

The compiled implementation lives in `/private/tmp/fatstack-r4-019/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp`, with its contract in that private tree. `dsp-lab.patch` and header/contract snapshots are retained here. The adapter uses maintained `dsp_lab.cpp.compare_programs` and disposable workspaces; scalar streams/hashes survive, generated binaries/outputs do not. Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/019/run.py
```

No timings, device operations, network, Git actions, production/shared source edits or descendants were used. No jobs remain.
