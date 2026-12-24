# Worker 041: reset-generation cache protection

Both native compiler policies pass **8,209 checks, zero failures**, including 4,353 counted resets, a complete uint8 generation rollover, frame collisions, uint64 frame boundaries with a changed source epoch, revisited source epochs, signed zero and a quiet-NaN payload. Both deliberately unsafe controls fail as intended: wrapping a generation without clearing tags resurrects a stale value; mutating an unchanged source identity returns a stale value.

The root native cache already clears Frame history on reset and writes nativeValid with each capture. Workers 003 and 026 explicitly invalidate tags on reset. This inspection found no missing reset-generation fix to apply to the root implementation. The new optional private DSP Lab API addresses generation wrap and observed source-epoch changes if a generation-tagged memo cache is subsequently chosen; it is not a claimed optimization or proposed production adoption.

The actual private DSP Lab source tree is `/private/tmp/fatstack-r4-041/dsp-lab`. `dsp-lab.patch` adds its generic header and API contract. Compile only against that tree. The API has fixed storage, no imposed floating arithmetic and no added audio latency; generation exhaustion performs O(Capacity) tag clearing. Immutable source identity and single-thread ownership remain mandatory. This concerns memoized values, not worker 016's audio-history reset or worker 038's event permits.

Run the initial frozen comparison with:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/041/run.py
```

The initial probe incorrectly emitted a literal reset count of 4,352. `probe-v2.cpp`, `V2-LOCK.json` and `run-v2.py` retain the correction using an actual counter; initial source/lock/output hashes remain untouched. Reproduce the corrected two-policy scalars with:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/041/run-v2.py
```

Commands, compiler diagnostics, binary and source hashes are in `result.json`, `LOCK.json`, `V2-LOCK.json` and `runs.json`. No full-wrapper, CPU, fidelity, ARM, hardware, listening, packaging or integration claim is made. No production/shared checkout edits, clocks, Git, network, device operations or audio corpus were used. No jobs remain.
