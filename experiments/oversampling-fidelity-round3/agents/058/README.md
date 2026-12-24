# SDK restore during active fades

Run `python3 experiments/oversampling-fidelity-round3/agents/058/run.py` from the repository root. This compiles two private, read-only instrumented consumers using their respective shared DSP Lab trees and retained production arithmetic flags. Only the fade-remaining accessor is added. No production or shared checkout is edited.

Both consumers reached an actual in-progress fade: BALANCED had 492 frames remaining, sparse050 had 475. The SDK dispatcher then restored a fresh adaptive chunk, a factory preset, or an actual released binary's legacy chunk. Each warmed consumer and its fresh comparator received an explicit `FatstackSkin::reset()` and the complete 5,550-frame stereo comparison included automation. A fourth adaptive case matched callback parity before restore. No gain/delay fitting or trimming was used.

Sparse050 is word-exact in all four comparisons. BALANCED retains two differing output words in each adaptive/preset/control comparison, peak <= 6.73772e-18, while legacy restore is exact. Callback parity alone did not remove the mismatch. These are retained exactness failures; neither the restore mechanism nor the separately known 44.1 kHz startup issue is established as their cause. Serialized state agrees before and after processing in all eight pairs, which is weaker than proving equality of all hidden DSP state.

All 62 malformed framing/extension calls were rejected without parameter-chunk or pending-mode mutation. Exact 17-parameter ID lineage matches the released binary. Both retained SDK regressions pass, each reporting 12,288 released-legacy automation output words with zero unequal words and 770 route checks. FSAC stores only its version and mode; transient fade/filter histories remain outside project chunks.

`result.json` retains commands, scalars, failures and source/dependency/binary/input/output hashes. Disposable numeric inputs and complete paired outputs are under `/private/tmp/fatstack-r3-058`. No CPU, listening, MPC execution, seamless continuation, or full hidden-state equality claim is made. The inherited 44.1 kHz issue was intentionally not conflated with this 48 kHz restoration test.
