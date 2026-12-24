# Worker 066: actual wrapper parameter contract

PASS for released 1.3.0, corrected CMSIS default and corrected CMSIS adaptive private artifacts. Each actual library was copied to `/private/tmp/fatstack-r4-066`, loaded through `VSTPluginMain`, and inspected through the existing SDK control/metadata API. No DSP Lab extension was needed: this is plugin-specific ABI and control-policy checking.

All 17 ordered IDs, full names, normalized defaults and 306 normalized set/readback cases pass across three wrappers (17 × 6 × 3). Each reports 32-frame latency. Output is −24…+12 dB with neutral normalized 2/3 (actual Float physical readback recorded in `result.json`); Gain is −36…+36 dB with neutral 1/2; oversampling remains ID `oversampling`, index 4, with four mapped choices. Exact outputs, commands and SHA256 source/binary hashes are in `result.json`.

Three deliberately incorrect expectations are rejected: swapping Output/Gain IDs, treating normalized Output 1/2 as neutral, and assigning Output the Gain range. These are assertion-level negative mapping controls against the actual returned metadata, not mutated binaries.

Reproduce from repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/066/run.py
```

Initial compilation failed because this host compiler did not discover the C++ standard headers (`fatal error: 'cstdint' file not found`). The final recipe uses the same explicit SDK C++ header path as the previous campaign and passes. No numerical tolerances or expectations were changed to obtain the pass. The manifest question and expected schema predate outputs; no separate immutable plan file was created for this small bounded audit.

This checks actual native wrapper control metadata/readback, assuming the existing SDK object layout matches these builds. It does not process audio, inspect DSP Gain FMA results, exercise state restore, qualify ARM/MPC behavior or establish quality/CPU improvements. No clocks, audio corpus, network, Git operations, device operations or production/shared edits. All jobs exited.
