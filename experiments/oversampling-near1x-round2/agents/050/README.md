# Worker 050: lazy lineage preparation

Run `run.py` with the pinned campaign interpreter after reconstructing worker043. The recipe privately stages043, applies `candidate.patch`, builds the actual SDK library, runs the actual chunk/schema/automation fixture, measures allocations using the existing private DSP Lab ledger, and compares16 complete original stereo records at48k/block37 against043. It invokes no CPU clocks.

Measured requested C++ heap: adaptive-only554,896 bytes; legacy-only670,640; both770,720. Thus never-loaded legacy storage saves215,824 bytes for a fresh adaptive instance. Once both lineages have loaded, neither graph is reclaimed. Four thousand direct prepared callbacks allocate zero tracked C++ bytes, and destruction restores the baseline. These allocation tests are separate from the actual SDK legacy chunk17920-word exact test and16 complete output comparisons.

Native AppleARM64 only. Initial SDK prepare may still happen on the first callback. The new-lineage preparation occurs before SDK reset inside validated chunk dispatch; the host must provide the desired control-thread lifecycle. No universal real-time, CPU, ARM/MPC, listening or quality-over1x claim follows.
