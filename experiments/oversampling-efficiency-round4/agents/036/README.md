# Worker 036: exact crossfade clock transport

The private `LinearCrossfadeClock` preserves the corrected island's original expression and advances once **after both channels**. Its state snapshot transports duration and remaining frames without allocation. It does not own or transport route IDs, FIR state, gains or signal history; the caller retains those responsibilities.

Both compiler policies passed 241,741 assertions and 160,089 exact Float word comparisons with zero mismatches. The probe composes actual caller-owned stereo delay rings through DSP Lab's existing `exchangeDelay`, runs complete 20,011-frame schedules at callbacks 1, 37, 128 and 511, and includes startup, reset, safety cancellation, attempted transitions during an active fade, and 828 snapshot transfers. It rejects 520 invalid restores without mutation. Signed zero, subnormals, Inf and NaN are retained; 312 stream output words are nonfinite.

Endpoint ownership matters. The first active frame has weight zero but still evaluates both original arithmetic terms; directly returning the previous sample changes the explicit Inf witness. The last active frame uses 511/512, and only the following idle frame returns the current sample directly. Advancing before mixing changes 120,096 words; advancing per channel changes 60,048 words. No endpoint was trimmed, aligned, normalized or fitted.

The actual compiled include is `/private/tmp/fatstack-r4-036/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_linear_crossfade_clock.hpp`. The actual private tree includes the proposal contract and runnable example. `dsp-lab.patch` reconstructs these additions; agent files are snapshots, not a generic include fallback. The maintained DSP Lab `compare_programs` API owns compilation and disposable build directories. Exact argv and scalar stderr are retained in `runs.json`; those temporary executables have been released.

Reproduce from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/036/run.py
```

This is standalone arithmetic/clock and delay-ring composition evidence. It does not establish complete-wrapper handover, actual CMSIS state compatibility, factor fidelity, CPU improvement, ARM/MPC execution, listening acceptance, 17-parameter state restoration or production readiness. It adds abstraction/state API but does not claim fewer instructions. Existing 8 kHz tail handover and 44.1 kHz startup failures remain open. No production, shared checkout, device, Git or network changes were made; no performance clocks or audio corpus were produced.
