# Worker 091: unconditional FIR postgain source regression

The actual corrected baseline and current root `transparency-holds/support` fixed-island sources preserve unconditional Float −0.1 dB multiplication on real CMSIS FIR output. Unlike workers 015/058, this checks the actual island pipeline and its `value()` function, with up/down filters, delayed metadata, gain automation and reset; it introduces no metadata cache or replacement poststage kernel.

Six native executables compile copied baseline, current-root and deliberately wrong flag-gated current-root sources under contraction-off/no-fast-math and compiler-default policies. Across 24 same-policy cases (2×/4×/8×, callbacks 1/37/128/511, both policies), all 98,352 complete stereo words match baseline. Baseline/current-root post-flag invariance and callback partitions have zero mismatches. The intentionally gated derivative differs in 9,360 words; setting its post flag true restores exact results. Its maximum complete-output error is 0.007150053977966309.

Supplemental ringing localization excludes only the three delayed impulse centers; it does not replace complete-output scores. Each factor has 384 mismatched ringing words. At 2×, frame 1631/right is −0.037254929542541504 corrected versus −0.03768635913729668 gated, difference 0.00043142959475517273, with both activity/post flags false. Inputs contain three asymmetric signed stereo impulses, complete startup/silence/tails, a gain timeline and an explicit frame1536 reset.

`PLAN.json` freezes 638 copied source/dependency files, vendor objects, runner/probe and input hashes before any compilation/capture. `captures-result.json` preserves the initial successful capture report; `result.json` adds final scope metadata. `wrong-flag-gating.patch` is the only source mutation. `ringing-PLAN.json` freezes the supplemental diagnostic before its captures. Every exact build/render command, binary/output hash, scalar and failure list is retained. There were no failed compile/render attempts.

Reproduce from repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/091/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/091/analyze-ringing.py
```

This is a 48 kHz actual fixed-island source integration check, not full-wrapper state, adaptive transitions, directional fidelity, CPU, ARM/device or listening qualification. Existing 8 kHz Color, 44.1 kHz startup and high-frequency response limitations remain. Plugin-specific probe code uses existing DSP Lab host transport and actual private copied DSP Lab headers; no generic mechanism was added, so no new shared API/contract patch is needed. No production/shared tree, parameters, pins, device, Git or corpus changed. All arrays were in memory. No jobs remain.
