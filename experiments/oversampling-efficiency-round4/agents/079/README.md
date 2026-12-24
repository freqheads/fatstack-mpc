# Worker 079: independent host semantics audit

Completed source/retained-record checks, without audio renders, CPU clocks, network, Git or device operations. Skills applied: FATSTACK and DSP Lab. Reproduce from repository root:

```sh
python3 experiments/oversampling-efficiency-round4/agents/079/audit.py
```

The owned `plan.json` freezes checked source hashes and the independent boundary-set witness before its scalar outputs. `result.json` retains exact source hashes, retained result summaries, receipt checks, schedule negatives and limitations. Temporary stdout: `/private/tmp/fatstack-r4-079/audit-stdout.json`.

All four historical receipt checks pass: actual `auto_host.cpp` translation unit, included base, binary and original build receipt. Primary clocks include Run.process packing/peak scan/plugin call/mode accounting and cursor progression. Supplemental clocks include prepared pointer setup/plugin call/cursor progression, excluding packing/peak scan; neither subtracts overhead. Supplemental partial callbacks wrap without resetting plugin state. Runtime pointer checks establish only 16-byte base alignment. Its whole-vector checksum can include stale output suffix after a partial callback, so does not establish full waveform parity.

An independent sorted-boundary-union witness reproduces retry3 callback counts **16397/447/133/37** for block1/37/128/511. The retained attempt2 reset-grid algorithm instead gives **16397/445/130/36**. Retry3 binary, plan and available planned source hashes match; retained qualification reports32 echo and32 actual no-event parity cases, with wrong-readback rejection. No fresh capture was run by this worker.

Production Output parameter source declares−24…+12dB: normalized.5=−6dB,2/3=0dB,.7=+1.2dB. Earlier handover’s neutral-trim label is wrong; the separate erratum preserves actual settings. Handover reads factor and latency, but does not independently read back Color/Output or effective sample rate. Its prefix20011 ends *before* the event at20011; it does not test that event’s execution. The retained384 comparison matrix and128 planned-history cases are exact at their actual declared host schedule; this worker did not duplicate them.

Native-cache source attaches validity to each history slot, clears history on reset and retains clip/postgain fallback for invalid cache values. Ceiling changes warm the path and clear crossfade; they do not introduce an epoch tag. Lived/compact/planned source changes and retained schedules remain distinct from prospective retry3.

V1 pooled future peak can loosen a relative allowance and is unqualified despite partial regression results. V2 source disables the span shortcut and uses chronological per-frame observations. The small retained scalar predicate example illustrates the nonmonotonic allowance; it is not a FIR or full-consumer rendered witness. The numerical budgets are engineering policy, not hearing thresholds or formal guarantees. No new V2 prefix, hardware, listening, CPU or promotion claim follows.

No jobs remain running.
