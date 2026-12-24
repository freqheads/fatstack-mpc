# Worker 064: 8 kHz Color failure localizes to native handover in the tail

Fresh execution of the retained 8 kHz Color regression reproduces the old corrected-CMSIS adaptive-versus-fixed failure under both wrapper compiler policies. This is regression evidence, not a new holdout or a fidelity result. No source or thresholds were changed.

The unchanged verified holdout host applies Color events immediately before samples 1,000, 3,448, 5,864 and 8,248. It reads back the original seven normalized controls, reports 32 frames of latency and splits callbacks at the declared event boundaries. Output is 0 dB (normalized 2/3); Fatness 90, initial Color 70, Gain +6 dB, Auto Gain off, Mix 100%. Rebuilt worker001 fixed/adaptive libraries preserve the corrected unconditional FIR −0.1 dB postgain. Native default-policy wrapper builds retain the existing vendor objects.

The bounded primary matrix comprises 144 renders: both policies, events on/off, callbacks 1/37/128/511, all four factors, plus 16 strict prefix checks ending exactly at sample 8,248. All 16 selected-1× fixed/adaptive comparisons and all 16 prefix checks are word-exact. The old oversampled event failure remains: worst complete-record RMS residual −40.4536766 dBFS and peak −24.3393744 dBFS. Events-off residuals are around 10⁻¹⁸, still word-unequal; DSP Lab's dB helper floors their displayed values at −240 dBFS, so raw linear errors are retained in every score.

At 8×, fixed/adaptive outputs are word-exact across all active event intervals, samples 1,000–9,000. The large discrepancy begins at absolute sample 11,080 in the zero-input tail. That boundary equals input end 9,000 + 80 detector history frames + 2,000 hold frames (0.25 seconds at 8 kHz). This is source-policy correlation, rather than a claim that an instrumented route trace proves the complete cause.

A separate prospective diagnostic derivative fixes that boundary and the 512-frame fade end at 11,592 before rendering 12 additional records. For callbacks 1 and 511 under both policies, adaptive 8× is word-exact to adaptive 1× throughout samples 11,592–12,000, while fixed 8× differs in all 816 stereo words (RMS 0.0452166, peak 0.0606780). Thus the large retained failure is associated with the return to the native result in the tail, rather than disagreement during the active Color events or a future-prefix leak. Why the supposedly safe native handover is so different from FIR output remains unresolved; detector-input linearity alone has not established full output-path equivalence.

Callback partition comparisons remain separate diagnostics. Event-on 8× callback differences are confined to tiny startup words; events-off can retain other inherited callback effects. No fitting, trimming, normalization, alignment or failure removal was used in complete-record scores. Window scores only localize the already retained complete-record failure.

`PLAN.json` and `LOCK.json` precede the primary renders. `TAIL-PLAN.json` and `TAIL-LOCK.json` retain the later diagnostic hypothesis and its source-derived boundaries before those renders. `records.json`, `prefix.json`, `partitions.json`, `tail-localization.json` and `commands.json` retain every scalar, command, trace and output hash. Input audio is the unchanged retained round-three input; generated outputs existed only in memory and disposable DSP Lab workspaces, then were released. No CPU clocks, new generic infrastructure, actual MPC/ARM execution, listening or full-chain reference qualification is claimed.

Run with the pinned interpreter:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/064/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/064/tail_probe.py
```
