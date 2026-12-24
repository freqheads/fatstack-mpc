# Worker 089: native failure receipts

All four requested failure modes are rejected in two repetitions. This is a transport and reporting result, not a DSP quality or CPU result.

| Failure | Actual execution | Observed result |
| --- | --- | --- |
| Stale output | Current coordinator CLI against an existing sentinel | Exit 2; sentinel hash unchanged; refusal captured externally without overwriting its directory |
| Invalid library | Current native host via quality-only coordinator | Exit 1; FAILURE.json has captured dlopen stderr; quality remains running, never complete |
| Missing symbol | A compiled loadable library lacking VSTPluginMain, through current host/coordinator | Exit 1; FAILURE.json stderr reports Missing entry; no complete quality result |
| Partial output | External Python renderer consumes input and exits 0 after writing only 8 of 8192 expected bytes plus stderr | Rejected for length; private structured error retains byte counts, return code and stderr |

Two supplemental missing-library preflight runs produce structured FAILURE.json records. This closes the earlier worker 099 reporting gap in the current coordinator; its original failure receipts remain copied in `prior099-negative-controls.json`.

The existing shared transport, even with captured stderr enabled, loses diagnostics on output-validation ValueError. The private DSP Lab proposal adds opt-in `structured_errors=True` and `RenderTransportError.receipt`. Existing default calls and the previous `capture_stderr` keyword remain compatible. Four focused checks confirm exact success bytes for default/captured/structured calls and the original ValueError for legacy partial-output calls. Source, API contracts and patch are in `proposal/` and `structured-errors-dsp-lab.patch`; the patch is relative to the existing private captured-stderr proposal, whose complete baseline is frozen in `source-snapshots/hosts-base.py`. No installed package or coordinator was changed.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/089/run.py
```

The runner compiles only the tiny missing-symbol library, executes quality-only controls and numeric transport data, and writes disposable artifacts under `/private/tmp/fatstack-r3-089`. It uses installed DSP Lab provenance/hash APIs; all source and report writes stay within worker 089 and its private temporary directory. Repeated invocations preserve previous temporary directories. `raw-receipts.json` keeps commands, exit codes, stderr and the complete coordinator receipts. `result.json` keeps source/binary/input/dependency hashes and limitations. Current coordinator source is frozen for provenance, not installed as a replacement.

No timing, devices, network, production edits, pins, Git operations or descendants. A stale-directory refusal intentionally has no receipt inside that directory. A synthetic short-output renderer tests the generic transport boundary, not a plugin's rendering behavior. No timeout, cancellation, resource-limit or all-exception coverage claim is made.
