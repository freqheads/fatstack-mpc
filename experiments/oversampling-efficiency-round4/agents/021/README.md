# Worker 021: persistent countdown ring scheduler

A private DSP Lab `RingCountdown<128>` proposal carries sequential index and remaining-to-wrap across callbacks. It consumes only contiguous runs, emits exact wrap events, rejects oversized advances without mutation and requires an explicit reset on discontinuous seeks. Unlike worker 017's stateless split-span query, it preserves sequential progress as mutable scheduler state.

Both contraction-off/no-fast-math and compiler-default native header builds passed **8,423,984 assertions each**, covering 262,312 committed frames, four lookbacks (0/16/32/80), callbacks 1/37/128/511, startup padding, resets, raw signed-zero/nonfinite payloads, overflow near UINT64_MAX, zero advances and boundary-sized runs. All 8,204 wrap events agree; 3,000 invalid advances reject unchanged. Deliberately wrapping at 127 instead of 128 produces 259,772 different address observations, establishing a sensitive negative control.

Source-level mask expressions counted at the relevant reference sample accesses total 1,311,560 versus 288 reset masks for the persistent cursors. These are **not** CPU measurements or compiled instruction counts. The candidate adds increments, decrements, branches, cursor storage and synchronization obligations; masking by 127 is already cheap. Optimizers may eliminate the apparent benefit. No plugin integration, total callback cost, SIMD/CMSIS behavior, fidelity over 1×, ARM execution or listening result is claimed. Original 8 kHz Color, 44.1 kHz startup and passband failures remain unresolved.

The countdown tracks committed history, not the detector's preobserved timeline. An adapter must reset every delayed cursor together and must not advance it from future/preobserved detector samples. Caller-owned audio history still needs the original initialization and postgain rules. No audio arithmetic or production file changed, so the corrected FIR postgain, 17 parameters, Output trim and 32-frame reported latency were not exercised or modified here.

`PLAN.json` and `LOCK.json` precede compilation/output. `runs.json` retains full compiler argv, scalar stderr streams and output hashes. The actual compiled header lives in `/private/tmp/fatstack-r4-021/dsp-lab/src/dsp_lab/include/dsp_lab`; the maintained DSP Lab `compare_programs` API handled disposable build workspaces. No generated audio or binary is retained in Git. `dsp-lab.patch` reconstructs the private header and API contract against the copied corrected-baseline DSP Lab source tree; wheel and full-consumer closure are not qualified.

Reproduce from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/021/run.py
```

No clocks or active jobs remain.
