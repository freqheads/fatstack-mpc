# Worker 043: physical filter edges within unchanged support

A single frozen physical-rate design improves 44.1 kHz response, but does **not** meet the prior isolated filter criteria. No production or full-plugin change is qualified.

The candidate keeps 257 prototype taps at 8×, nested 129/65 taps at 4×/2×, a 32-base-frame pair group delay and a 64-frame pair support. It targets a physical 20 kHz pass edge and the reflected stop edge `base_rate − 20 kHz`. This means 20–24.1 kHz at 44.1 kHz, versus 20–28 kHz at 48 kHz. The design reuses the existing private DSP Lab phase-constrained least-squares proposal from round three, compiled/imported from an actual copied DSP Lab source tree. It does not change its grid, weights or support after observing responses.

At 44.1 kHz, the corrected baseline pair response at 20 kHz is approximately −2.2395 dB. The physical-edge candidate improves that to −0.79935/−0.79922/−0.79916 dB at 2×/4×/8×. Its individual stopband maxima are approximately −64.41/−64.54/−64.64 dB. All three still fail the existing isolated engineering gates of 0.1 dB maximum pair passband deviation and −75 dB individual stopband maximum. These are inherited engineering checks, not approved hearing limits. The candidate is rejected under those checks; this one bounded design does not prove every possible filter infeasible.

At 48 kHz, every candidate coefficient is byte-identical to the corrected baseline at each factor, and the inherited isolated checks pass. Five malformed rate/factor cases reject. Rates at or below 40 kHz cannot place a 20 kHz pass edge strictly below base Nyquist and are explicitly unsupported; this does not fix the known 8 kHz Color failure.

`run.py` retains 12 response records, exact edge probes, coefficients and hashes. The dense response grid is independent of the design grid. Its passband maximum excludes a possible final fractional grid gap; the exact 20 kHz response is reported separately and is the more adverse endpoint in these cases. This measurement detail does not change any pass/fail result. No gain or delay fitting, output trimming, normalization, audio rendering or corpus was used.

The original unconditional −0.1 dB postgain remains separate: result probes also show the pair response with that gain included. `PhysicalGuardbandCoefficients.h` is an isolated, Fatstack-specific candidate table with exact rate dispatch. It is not integrated into the wrapper. Existing rate changes would require explicit filter reprepare, detector-bound updates and validated state handover; merely replacing the table is insufficient. The unchanged reported 32 frames is an analytical design property here, not a new measured wrapper latency result.

The response calculation quantizes coefficients to Float32 and evaluates them using Float64 SciPy `freqz`. Actual CMSIS arithmetic, compiler contraction, nonlinear distortion/aliases, full-chain reference convergence, CPU, ARM execution, hardware and listening remain unverified. Existing 44.1 kHz high-pass startup and 8 kHz Color failures remain open.

Run from the repository root:

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/043/run.py
```

No jobs remain after the run.
