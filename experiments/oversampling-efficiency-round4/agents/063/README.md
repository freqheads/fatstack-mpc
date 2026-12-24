# 063: inherited 44.1 kHz startup partition witness

The corrected source still exhibits the upstream high-pass startup failure. All **128 instrumented complete stereo outputs are word-exact to their matching worker001 compiled controls**, covering default/adaptive selected1×, contraction-off/default wrapper policies, two profiles, two sample rates, four callbacks and two lifecycle variants. No active oversampling is required for this witness.

At 44.1 kHz with the fresh lifecycle, all 24 non-scalar comparisons fail; worst peak residual is **1.9771041870117188**. Stage0 output is exact across partitions. Stage1 (the second high-pass filter) first differs at frame0: callback1 is asleep while callbacks37/128/511 are awake. For the dense off-policy example, stage0 begins at `[8.5363263e-9, 1.1549148e-8]`. The sleeping second stage passes those values through; awake processing instead produces approximately `[4.2864041e-13, 5.7992532e-13]`. Final delayed output first differs at frame32.

The activity scan covers a chunk, and the high-pass coefficient ramp advances only while awake. Thus a later active sample in a larger chunk changes the second stage's initial activity/ramp timeline. These newly captured traces independently reproduce the earlier diagnosis. The mismatch is before limiter/island processing and is not uniquely an adaptive FIR regression.

At 48 kHz all tested partitions match. Preparing first, then issuing a no-op same-rate notification also makes all tested 44.1 kHz partitions exact. That lifecycle replaces startup ramp behavior and is a diagnostic control, **not an approved transparent fix**. Preserving released startup semantics and enforcing partition invariance conflict on this witness.

`PLAN.json` and `LOCK.json` precede compilation/output capture. `probe.cpp` composes the prior plugin-specific056 host/observer; `instrumentation.patch` adds only stage recording to a private copied corrected source. Existing DSP Lab provenance/workspace APIs handle hashes and per-case disposable files. No new generic framework was added. Each complete record retains input/output/stage hashes, unfitted RMS/peak, first mismatches and stage scalar evidence. Generated arrays were released case by case; no audio corpus remains.

Control binary hashes are supplemental post-capture readings, explicitly identified as such. Wrapper compiler policy does not rebuild vendor objects or establish ARM behavior. This reused witness is a regression, not a fresh holdout, fidelity oracle, CPU measurement, listening test or hardware result. No production change is proposed.

Reproduce in a fresh owned stage with the study interpreter and `run.py`; the script intentionally refuses an existing source-tree destination.
