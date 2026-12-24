# Worker 065: valid legacy/full-core lineage

The corrected CMSIS prototype passes this bounded native SDK regression: all 17 parameter IDs retain order, normalized oversampling choices roundtrip to 1×/2×/4×/8× across both lineages (eight restores), all seven presets preserve −11.5 dB Output trim across both lineages (14 checks), and reported latency remains 32 frames. The actual released library and rebuilt legacy route match all 12,288 tested Float words during factor automation; 770 adaptive ceiling checks also pass.

The negative control uses a structurally valid legacy chunk after an adaptive restore: direct `internalLoadState` without dispatcher staging retains the wrong adaptive lineage. The real dispatcher restores legacy lineage correctly. Alternate restore paths therefore require qualification; parameter-only automation cannot encode lineage.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/065/run.py
```

`plan.json` freezes source hashes and the contraction-off/no-fast-math recipe before compilation. `result.json` records exact commands, dependency/source/binary hashes, scalar results and limits. `baseline.cpp` derives the prior SDK test from the corrected source stage, removing malformed-state checks; its inherited `assertions:21` text is historical, not a newly counted assertion total. `host.cpp` adds this worker's valid-state and negative-lineage checks. No production/shared edits or generic extension.

Temporary copied sources, executable and logs remain under `/private/tmp/fatstack-r4-065`. The original corrected DSP Lab/header/object and released-library dependencies must remain available. First tool invocation timed out during compilation; the completed retry passed. No NaN/malformed audio, fitting, CPU clocks, MPC execution, hardware/listening claims or promotion. This is 48 kHz/128-frame native evidence only; known low-rate Color, 44.1 kHz startup and HF limits remain unchanged. No jobs remain running.
