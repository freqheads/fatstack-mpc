# Worker 047: paired sample loads with ordered accumulation

The changed kernel matches its rebuilt same-policy ordered scalar control exactly for 12,288 complete windows per policy (corrected 2×/4×/8× guardband taps; cold zero history, 3072 active sine samples and 1024 zero tail samples). Both contraction-off/no-fast-math and SDK-default native compilation have zero bit mismatches. Different output hashes across compiler policies demonstrate why these policies are kept separate.

This does not vindicate the previously failed symmetric pre-add. The explicit old-mechanism negative control differs on 8,275 windows with contraction off and 8,265 with SDK defaults, peak 4.76837158203125e-7 for both. `(FLT_MAX+FLT_MAX)*.25` still overflows; both ordered and new paired-load kernels remain finite on this witness. Do not repeat the unchanged pre-add mechanism as a transparent optimization.

The proposal pairs mirrored sample loads into caller scratch, then performs every multiplication and accumulation in original ascending order. It adds scratch traffic and saves no multiplications. No speedup is claimed. Compiler optimization may eliminate or transform scratch. This is a kernel investigation, not a consumer candidate: no CMSIS accumulation-order, full plugin, polyphase interpolation, state, latency, quality-over-1×, CPU or hardware qualification. Known 8 kHz Color, 44.1 kHz startup and HF-response failures remain unaddressed.

`run.py` creates an actual private DSP Lab source copy at `/private/tmp/fatstack-r4-047/dsp-lab`, adds a generic header with API/ownership/arithmetic contract and documents it. `dsp-lab.patch` reproduces those additions without shared edits. The compiler commands, binary/source hashes and scalar results are in `result.json`; `LOCK.json` freezes source/settings before compiled outputs. Dense windows remain only in process memory; no audio corpus is retained.

Reproduce from the repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/047/run.py
```

The first compile exposed that `taps()` returns double storage. Its full error and initial source lock are retained in `initial-compile-failure.json` and `initial-LOCK.json`; the named corrected run explicitly converts coefficients to Float32, matching round-three worker 037's conversion. No numerical result from the failed compile is claimed. Temporary sources are available at handoff but not durable. No active jobs remain.
