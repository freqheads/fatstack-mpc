# Worker 038: cached detector event boundaries

Implemented an explicit private DSP Lab `DetectorPermitCache` extension, copied from the corrected CMSIS baseline's actual DSP Lab source tree into `/private/tmp/fatstack-r4-038/dsp-lab`. The reusable header and API contract are in `dsp-lab.patch`; the runnable probe is retained alongside the patch. No plugin code was changed or integrated.

The cache snapshots distinct control/rate/reset/event generations and an aggregate serial. A caller-supplied observation identity, first frame and span count prevent reuse across different observations/spans. Pending observation transitions invalidate the cache; pending observations cannot publish or consume permits. Stale computation results cannot be published after an event. Negative detector decisions are cacheable and are distinguished from misses. Generation overflow fails closed. Callers must split event-crossing spans and deliver every relevant event; mutation is not automatically detected.

Both contraction-off and SDK-default native builds pass **8,234 assertions each**, including 2,048 actual shared `MonotonicWindow<double,81>` detector observations, 6,144 repeated cached reads, 1,358 positive and 690 negative observations, 18 invalidations and zero decision mismatches. A generation-free negative control incorrectly accepts all four stale permits; this cache accepts zero. Repeat reads are synthetic correctness exercises, not measured detector work eliminated in the actual plugin.

The initial builds failed because the compiler did not locate libc++ headers. `initial-build-failure.json` and `initial-plan.json` retain that failure. The named corrected recipe supplies the existing macOS SDK libc++ include directory. Its exact argv, binary/source/patch hashes and scalar results are in `result.json`; `plan.json` was written before compilation/output. No timing was performed.

Reproduce from the repository root:

```sh
python3 experiments/oversampling-efficiency-round4/agents/038/run.py
```

The runner copies baseline `src` and DSP Lab trees before adding its header/docs, then compiles/runs the two policies. It overwrites only this worker's derivative result and its private temporary stage; preserve previous receipts before repeating an independently frozen experiment. The baseline `/private/tmp/fatstack-r3-post-balanced` must exist. Temporary-stage availability is not promised. The probe source and full added header/docs patch survive in this study.

To apply the reusable proposal to a separate copy of that baseline DSP Lab tree:

```sh
patch -p1 -d /absolute/path/to/private/dsp-lab < experiments/oversampling-efficiency-round4/agents/038/dsp-lab.patch
```

This is a bounded standalone mechanism probe, not full-plugin event integration, a waveform preservation test, fidelity over 1x, CPU savings, target execution or hardware qualification. The copied limiter file hash matches its corrected parent; unconditional FIR -0.1 dB gain is untouched. Parameter IDs, Output trim and 32-frame latency were not changed or newly executed. Known 8 kHz Color, 44.1 kHz startup, HF response and sustained-quiet/replay failures remain. No jobs remain running.
