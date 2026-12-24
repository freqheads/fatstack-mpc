# Worker 067: factory preset Output trim state lineage

Passed a native state/control probe of all seven factory programs at −24, −9.5, 0, +3.25, +10 and +12 dB, with two selections each under legacy and adaptive lineage. All 168 selections preserved physical trim and normalized readback. The serialized Output ID, physical Float and normalized Float matched in all 168 modern chunks; 252 valid modern/legacy roundtrips preserved the tested trim and lineage.

Two sensitive negative controls passed: normalized 0.5 reads −6 dB rather than neutral; a valid modern chunk containing +3.25 dB plain Output and inconsistent normalized 0.5 restores the physical value. Neutral is normalized 2/3. The seven program names were unique, the 17-parameter count and 32-frame reported delay were unchanged, and presets selected 1× while preserving lineage.

Run from repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/067/run.py
```

The source copy and executable reside in `/private/tmp/fatstack-r4-067`; actual compiler argv, dependency hashes, diagnostics and scalar counters are in `result.json`. `plan.json` was written before compilation/execution. Existing DSP Lab provenance and runtime headers are reused. The C++ chunk adapter and assertions are Fatstack-specific state semantics; no generic implementation or private DSP Lab extension was needed. No full-core audio repeat, audio retention, clocks, hardware, CPU or sonic qualification. No jobs remain.
