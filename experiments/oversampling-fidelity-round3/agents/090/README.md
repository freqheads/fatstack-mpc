# Worker 090: untimed paired adapter audit

The original six candidate/fixed pairs pass 48 bounded factor/kind repeat checks (96 render invocations), six adaptive-1× versus fixed-1× identities, and six gain/factor sensitivity controls. No timing entrypoint was called. The numeric fixture uses 4097 frames, 48 kHz, block 128, including a partial last callback. Repeated fresh instances return word-identical output and trace. This does not establish warmed benchmark output equivalence or complete consumer quality.

The current mono_hot adapter duplicates busy_transients left into right and retains busy controls [65,60,0]. The historical worker050 direct workload('mono_hot') instead fell through to the silence/wake fixture with [55,35,0]; that earlier label must not be interpreted as the corrected fixture.

Actual recorded commands for all six fixed/adaptive pairs match except output path and FATSTACK_ISLAND_AUTO. Both retain -ffp-contract=off and -fno-fast-math. Reports, current sources, binaries, adapter, host and fixture identities are hashed. This checks recorded command pairing; it does not independently rebuild historical system-header closure.

The paired driver passes the same input bytes, controls, rate, block, frame count and callback count to each member. Every invocation starts a fresh process/instance. State stays continuous for three complete warmup clips, another 64 callbacks and the measured cyclic clip. Setup is outside that boundary. The measured operation includes host input copies/peak scan and the entire plugin processReplacing callback, including active detector, history, replay, transitions and internal output copies. Host output interleaving serialization is excluded because benchmark passes nullptr; checksumming is after timing. Metadata's “output” cost wording should mean plugin output work, not transport serialization. Selected-mode counts cannot establish physical work counts.

The driver requires an explicit per-candidate fixed mapping but cannot certify an arbitrary user-supplied library is kernel matched; provenance remains a precondition. The two prospective postfix derivatives are outside these frozen six checks and need their own identity lock. No CPU, deadline, quality-over-1×, listening or hardware claim follows.

Run `run.py`, then `build_audit.py`, with `/private/tmp/fatstack-1.3-release-venv/bin/python`. Results are in result.json and build-audit.json. The WORKER contract's coordinator/NEXT_STEPS.md did not exist at inspection; actual final-measurement-plan.json and tasks.json were used.
