# FIR optimization results

The optional CMSIS backend reduced whole-wrapper processing time by **21.8–24.4% on the MPC XL** at 2×–8× oversampling. The simpler order-preserving block FIR saved **14.8–17.4%**. CMSIS saved a further **8.0–8.5%** relative to that block FIR. There was no meaningful 1× improvement, where the FIR is bypassed.

**Status:** experimental, opt-in, not merged or enabled in the released plugin. Device measurements used a standalone ABI host, with playback stopped and the MPC app still running. The installed Fatstack 1.2.0 and project were not changed. Both temporary benchmark folders were removed.

## MPC XL measurements

MPC XL, OS 3.11.0.12, four Cortex-A55 cores (`0xd05`, maximum 1.8 GHz) and four Cortex-A76 cores (`0xd0b`, maximum 2.4 GHz). CPU affinity was unchanged, so these are whole-device scheduler measurements, not A55-only timings. Compiled for `aarch64-linux-gnu.2.31` / `cortex_a55` with SDK Zig. All variants use O2, no fast math and no FP contraction. The whole audio wrapper is timed, including metering and nonlinear processing, at 48 kHz, stereo, Fatness 55%, Color 48%, Gain 0 dB, Auto Gain off, Mix 100%.

Each cell is the median of three pass medians, in microseconds per callback. Each pass has seven repeat averages, calibrated toward 40 ms per repeat. Backend order rotates across passes and cases. These figures measure processing time, not CPU percentage reported by the MPC app.

| Frames | Oversampling | Original µs | Ordered FIR µs | CMSIS µs | CMSIS time saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 1× | 10.65 | 10.55 | 10.48 | 1.6% |
| 32 | 2× | 28.19 | 23.41 | 21.45 | 23.9% |
| 32 | 4× | 52.92 | 43.70 | 40.02 | 24.4% |
| 32 | 8× | 102.33 | 87.12 | 79.76 | 22.1% |
| 128 | 1× | 41.08 | 40.64 | 40.51 | 1.4% |
| 128 | 2× | 114.23 | 94.40 | 86.54 | 24.2% |
| 128 | 4× | 216.17 | 179.01 | 163.80 | 24.2% |
| 128 | 8× | 421.09 | 358.86 | 328.42 | 22.0% |
| 512 | 1× | 165.60 | 163.23 | 163.27 | 1.4% |
| 512 | 2× | 460.20 | 380.83 | 350.32 | 23.9% |
| 512 | 4× | 877.17 | 725.22 | 664.90 | 24.2% |
| 512 | 8× | 1708.64 | 1455.66 | 1336.78 | 21.8% |

For example, 128-frame / 4× processing fell from 216.17 µs to 163.80 µs. The callback interval at 48 kHz is 2,666.67 µs. The small 1× differences are treated as code-layout/timing noise rather than an optimization claim.

## Correctness and memory

All **160 cases and 3,932,160 Float words per candidate** matched the frozen wrapper exactly on both macOS ARM64 and the MPC. The cohort covers 8/44.1/48/96/192 kHz, initial blocks 1/37/128/511, 1×–8×, static and automated modes, controls, programs, reset, silence/tails, same-rate notification, capacity growth to 1024, nonfinite-input sanitization and selected in-place cases. There was no fitted gain, alignment, normalization or latency compensation. The wrapper still reports 32 frames of latency.

CMSIS accumulates doubles in a different order; exact Float output in this cohort is not a universal identity guarantee. The ordered backend retains newest-first sum order under the tested strict-FP recipe. These are comparisons to frozen Fatstack, not new measurements against Sausage Fattener or a listening study.

Both optional backends report **77,744 bytes (75.9 KiB)** of additional coefficient/history/sample-buffer vector capacity per instance, including the preconfigured oversampling engines even when 1× is selected. Phase-kernel objects, container/allocator overhead, existing Float workspaces and the rest of the plugin are excluded. This is not total process memory. The initial full-callback scratch design reported 829,184 bytes; fixed 64-frame FIR chunks reduced the reported buffers by 90.6% while preserving nonlinear-core call boundaries.

## Native Mac measurements

Apple ARM64 / macOS; exact compiler/platform strings are retained in `results/verification.json`. These timings are separate evidence, not estimates of MPC performance.

| Frames | Oversampling | Original µs | Ordered FIR µs | CMSIS µs | CMSIS time saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 1× | 4.15 | 4.06 | 4.13 | 0.5% |
| 32 | 2× | 11.65 | 8.92 | 8.66 | 25.7% |
| 32 | 4× | 22.38 | 17.22 | 17.52 | 21.7% |
| 32 | 8× | 46.83 | 35.01 | 34.10 | 27.2% |
| 128 | 1× | 16.01 | 15.84 | 15.82 | 1.2% |
| 128 | 2× | 45.64 | 36.08 | 35.32 | 22.6% |
| 128 | 4× | 93.27 | 71.81 | 69.47 | 25.5% |
| 128 | 8× | 191.83 | 141.57 | 137.45 | 28.3% |
| 512 | 1× | 63.30 | 62.98 | 62.80 | 0.8% |
| 512 | 2× | 180.28 | 144.26 | 140.46 | 22.1% |
| 512 | 4× | 368.74 | 281.26 | 274.70 | 25.5% |
| 512 | 8× | 751.11 | 557.79 | 546.60 | 27.2% |

## Validation and remaining limits

- DSP Lab: 93 Python tests; six native CTest cases; wheel/sdist; fresh wheel and CMake-installed-header consumers passed. A fresh installation from the published immutable experiment pin rebuilt Fatstack and passed all 160 comparisons.
- CMSIS FIR/decimator C kernels and their C++ adapters passed ASan/UBSan. Fully instrumented plugin libraries and host also passed all 160 native comparisons.
- Fatstack’s six Python tests and tracked-audio hygiene check passed. Production/default backend 0 matched frozen source exactly in both platform cohorts.
- Raw timing reports retain min/median/max repeat averages plus 256 individual callback observations per case/pass. Observed callback p99/max values are not worst-case execution bounds. No CPU affinity, governor, priority, firmware or app setting was changed. Playback was stopped; this is not a loaded-project stress test.
- All observed MPC callbacks finished within 26.3% of their callback interval. On the Mac, one original-backend 128-frame / 4× callback took 2.709 ms against a 2.667 ms interval; that stall is retained. Neither experimental backend exceeded an interval in these observations. This limited sample cannot establish a deadline guarantee.
- Rates beyond the declared cohort, ARM32, other compilers, high-polyphony/many-instance projects, active app audio scheduling and listening acceptance remain unqualified. Keep the default backend until the intended supported targets and app-host behavior are accepted.

## Reproduce and inspect

See [the build recipe](README.md), [declared plan](PLAN.json), [validation receipt](results/verification.json), [MPC raw timings](results/mpc-benchmark.json) and [MPC comparison](results/mpc-comparison.json). Build reports retain commands and hashes, including the unchanged upstream CMSIS source and license. The experiment pins DSP Lab `3bdbb541d845dd3f1a33e23776d425d62d633486`; the production pin stays unchanged. The first device launch did not execute because `timeout` is absent; the successful runner uses an internal ten-minute watchdog.
