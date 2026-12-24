# Worker 083 — selected 2× lineage and reachable routes

The corrected CMSIS adaptive prototype passes the bounded native contract. This is a state/routing audit, not a fidelity or CPU result.

Actual SDK dispatch restores selected 2× identically as plain choice index 1 / normalized 1/3 under both absent-metadata legacy full-core lineage and FSAC adaptive lineage. Two save/load roundtrips preserve lineage, Output −11.5 dB, all 17 parameter IDs and reported 32-frame latency. Complete plugin processing for each lineage accounts for 0 legacy versus 14,080 adaptive island-counter frames; both run 110 stereo blocks of 128 frames. No new toggle is added.

The direct island probe performs 101,530 assertions at 8/44.1/48/96/192 kHz, including quiet startup, one hot sample, settling and a warm 8×→2× ceiling drop. Reachable routes are 1 (2× FIR) and 4 (native linear shortcut carrying the selected-2× certificate). No 4× or 8× path is reached. Counters retain 101,525 frames in factor bin 1, ten switches, 320 replay frames and five safety upshifts. **Factor-bin counters conflate actual FIR and certified native spans** and cannot establish FIR duty by themselves.

The wrong-lineage negative is reproduced: after adaptive restoration, direct SDK `internalLoadState` of an absent-marker legacy chunk leaves adaptive lineage active. Correct custom `effSetChunk` staging clears it. A fresh parameter-only restoration of normalized 1/3 also stays adaptive: old-project identity cannot be inferred from parameter values alone. Actual MPC project metadata preservation remains unproven.

Reproduce using `/private/tmp/fatstack-1.3-release-venv/bin/python agents/083/run.py` from this campaign directory. `plan.json` and `result.json` retain exact compiler commands, source/dependency hashes and scalars. The temporary copied source and binary are `/private/tmp/fatstack-r4-083`; retained source is `probe.cpp`. Missing temporary files must not be treated as newly verified evidence. Shared DSP Lab FIR/LUT/window APIs are reused unchanged; this plugin-specific policy probe adds no generic infrastructure.

No clocks, network, Git operations, device writes or background jobs. No production/shared files modified. Direct island capture uses one-frame observations; full plugin execution here is only 48 kHz/128. No SDK-default contraction, ARM/MPC, fidelity, CPU or listening claim. Existing 8 kHz Color, 44.1 kHz startup and high-frequency response failures remain unchanged.

Development provenance limitation: the initial development run preceded the added integrated-plugin counter check. Its first plan/result files were overwritten during that local iteration, contrary to the freeze-retention rule. `development-iteration.json` retains the initial observed scalars and explicitly records unavailable first-run source hashes. The final plan/result correspond to the retained final source; no first-run immutable provenance is claimed.
