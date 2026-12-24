# Worker 017: split circular history traversal

A private DSP Lab `ringSpans<Capacity>` view returns up to two chronological contiguous ranges. It replaces per-visited-frame ring masking with one mask per nonempty query and preserves the original order without sample arithmetic. The actual compiled header and contract live under `/private/tmp/fatstack-r4-017/dsp-lab`; retained snapshots and `dsp-lab.patch` reconstruct the proposal.

Both contraction-off/no-fast-math and compiler-default native builds passed 49,920,522 assertions each, with zero mismatches. The probe visits 5,520,000 frames across 120,000 queries, including initialized startup, unsigned lookback and index overflow, five history resets, wraparound, 16/32/80-frame lookbacks and 64-frame replay. Float/double signed zeros, subnormals, infinities and NaN payloads are checked as bytes. Three oversized counts are rejected without modifying caller output. A deliberately wrong second-span traversal differs at 2,024,118 index visits.

The source-level mask counter falls from 5,520,000 to 96,000 for this schedule. This is not an instruction count or CPU result: compilers may optimize the original loop, and split setup/branches may lose for short ranges. No processing clocks ran. No plugin wrapper, actual CMSIS render, FIR/native handover, full stereo audio, wheel, ARM execution, fidelity or listening claim follows. Existing 8 kHz Color, 44.1 kHz startup and passband failures remain unresolved. This view does not touch activity, postgain, 17 parameters, Output trim or the 32-frame latency contract.

The first run retained only scalar stdout hashes through the maintained `dsp_lab.cpp.compare_programs` API. `AMENDMENT.json` prospectively adds an identical stderr scalar copy, preserving the first lock/results. The second run uses the same mechanism, inputs and acceptance. Its stdout hash is unchanged; scalar values are now retained in `runs.json`. There were no failed builds or assertions.

Run from the repository root:

`/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/017/run.py`

The maintained DSP Lab API owns disposable compile/run workspaces and removes binaries afterward. No audio or dense arrays were created. The source tree remains available at the stated private path at completion; result hashes describe retained files, not guaranteed future temporary-path availability.
