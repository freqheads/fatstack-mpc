# Worker 062: prospective matrix and event boundaries

Twelve input records were independently reconstructed from the scalar definitions using DSP Lab signals. All Float32 words and hashes agree with the frozen 059/060/061 recipes, including the explicit 060 timeline clarification. Temporary input files were deleted case by case; no candidate outputs or audio corpus were created.

The prospective matrix has 192 case/rate/callback/ceiling cells. At most two final candidates plus the explicit corrected CMSIS control produce at most 576 records per arithmetic policy, or 1,152 for two policies and one processing mode. Root must separately freeze exact candidate/control hashes and supported modes before outputs. This matrix contains no mutable future CPU plan.

All four callback partitions cover every frame exactly once and preserve Color events before samples 0, 37, 1023, 8191 and 14349. Preserving original callback boundaries while adding event boundaries produces 16,397 / 447 / 133 / 37 process segments for callbacks 1 / 37 / 128 / 511. Rounding events up changes 0 / 43 / 208 / 1,950 intended timeline frames. Dropping the final partial callback loses 6 / 13 / 45 frames at callbacks 37 / 128 / 511. The supplemental negative control also detects restarting oscillator phase at each burst.

These checks establish the intended input and schedule contract. They do not verify a host, plugin readback, native output or reset behavior. Root owns the new arbitrary-event host and its separate echo/no-event qualification. No host implementation was duplicated here. No fidelity, CPU, listening or MPC qualification follows. Existing sample-rate and response failures remain open.

Run `verify.py` and `phase_negative.py` with the pinned interpreter in `resources.json`. `PLAN.json` and `LOCK.json` precede verification; `result.json` retains the primary scalar record, and `phase-negative.json` is a separate supplemental negative witness. Only existing DSP Lab APIs were composed; no new reusable mechanism or dependency change was needed.
