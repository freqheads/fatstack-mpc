# Worker 052: settled smoothing dispatch

Implemented a private DSP Lab `SettledSmoothingDispatch` that reuses an observed **bitwise** fixed point only while state, target, coefficient and tolerance bits remain identical. It delegates to the existing shared smoother; it does not alter its explicit FMA or stagnation snapping. Caller retains chunk absorption, wake elapsed-decay calculation, active-frame cadence, dirty membership and reset. See [CONTRACT.md](CONTRACT.md) for environment and side-effect exclusions.

Both contraction-off and compiler-default native builds passed **4,024,320 state comparisons**, with **zero bit mismatches** and **815,054 dispatch hits** each. Tested rates: 8/44.1/48/96/192 kHz; callbacks: 1/37/128/511; internal chunks: 64. Every emitted control state is compared online, including startup, synthetic automation, sleep/wake, reset and tails. Signed-zero, subnormal, infinity/NaN and coefficient-change witnesses are included. The negative `state == target` shortcut loses signed zero; a prior fixed point must not be reused after coefficient changes. Existing DSP Lab runtime C++ contracts passed. Skipped FMA counts do not establish a CPU improvement.

The actual `smoothFloat` body is extracted from corrected CMSIS baseline `/private/tmp/fatstack-r3-post-balanced/src/FatstackCore.h`, not reconstructed. This is a bounded smoothing/control-cadence probe with synthetic caller schedules. It does **not** rebuild/render the complete consumer or qualify its audio, ARM, CPU, hardware or listening behavior. The production default wrapper, 17 parameter IDs, preset trim, latency and dependency pins are untouched.

Private actual DSP Lab tree: `/private/tmp/fatstack-r4-052/dsp-lab`. Reusable header, API/contract documentation and test are in [dsp-lab.patch](dsp-lab.patch); apply [dsp-lab-probe-completeness.patch](dsp-lab-probe-completeness.patch) afterward to include its extracted source fixture. All retained sources are local text; no audio corpus was created.

Reproduce on this machine with a fresh worker stage (or retain the existing stage unchanged):

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/052/run.py
```

[LOCK-build-sdk.json](LOCK-build-sdk.json) records exact compile commands and SHA-256 identities before outputs. [result.json](result.json) holds scalars, binary/source/patch hashes and all limitations. The initial wrapper/core lookup assertion and missing-default-libc++ compilation failure are retained in `preflight-failure.json` and `compiler-failure.json`; the failed compiler lock remains `LOCK.json`. The successful derivative explicitly selects the installed macOS SDK and libc++ include path, without changing probe or DSP arithmetic.

No running jobs remain. No clocks, Git operations, network, device operations, production changes or shared-tree edits were performed.
