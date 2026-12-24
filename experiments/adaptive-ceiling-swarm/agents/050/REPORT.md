# Worker050: actual SDK dual graph state migration pilot

`run.py` stages source under `/private/tmp/fatstack-swarm-050`, applies worker003 ceiling logic, compiles actual SDK wrapper and runs `test.cpp`. `dual-graph.patch` is the wrapper change relative to current source. Production remains untouched.

Actual released dylib generates the legacy chunk; candidate loads it through SDK dispatcher, then compares rendered output including live factor automation: **12,288 Float words, zero unequal words**. Real SDK hook/dispatch checks also cover fresh adaptive construction, adaptive save/load, empty extras after adaptive load, legacy marker0 save, and unsupported marker rejection. See evidence.json. The test stdout assertion count is a label from the initial cohort, not an independently maintained assertion counter.

SDK does not call loadExtraState for empty extras. The plugin dispatcher therefore validates framing and marker before SDK mutation, stages absent marker as legacy and applies graph identity during reset. Both legacy full-core engine array and adaptive limiter graph are prepared outside audio callback. Only selected graph processes audio. Existing 17 parameters remain.

This is a bounded native pilot, not a complete promotion gate. Missing evidence: exhaustive factory cases, sanitizers/threading, rate/block cross-graph cohorts, memory budget, full adaptive waveform/quality cohorts and MPC execution. Current factory selection retains graph lineage; presets still select1x. No CPU timing, install, release or hardware claims.
