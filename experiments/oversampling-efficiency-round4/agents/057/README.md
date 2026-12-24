# Worker 057: external silence does not drain retained FIR state

All 24 actual CMSIS kernel cases passed the declared checks: f32/f64, 2×/4×/8× coefficient plans, ordinary FIR and phase-0 decimator, contraction-off and compiler-default wrapper policies. Both reuse the existing CMSIS objects. Input-only silence is falsified: the first silence after an impulse retains peaks of 0.48709 / 0.243545 / 0.121773 for the 65/129/257-tap plans. No tail was discarded.

The private DSP Lab extension adds `canonicalZeroHistory()` to both CMSIS wrappers. It is a sufficient condition at the individual FIR boundary, requiring canonical +0 in every live history word and finite coefficients. After exactly N−1 consumed zero samples (rounded up to a legal stride), each case certifies drained history. Ordinary FIR drain counts are 64/128/256 blocks; decimators drain in 32 blocks. Every case then produces 70 positive-zero outputs and matches a freshly reset control exactly through a resumed impulse and its tail: zero unequal comparisons. Signed negative zero, subnormal, NaN and infinity history, and nonfinite coefficients reject; reset recovers. These are conservative state checks, not amplitude tolerances.

The proof uses finite FIR support: each call overwrites the input section before processing and copies the last N−1 consumed words into active history. Once that retained support is +0, only future nonzero input can re-excite it. Scratch/padding is not live history. For cascades, account for each support, phase and delay, and require zero-preserving intermediate processing. External input silence cannot establish this premise when upstream Color/IIR state remains active. The root tail-history report proves that upstream inputs matched routes and still contained the ~4 kHz tail; this work does not duplicate or replace the root transparency guard.

No complete limiter-island/plugin optimization is installed or qualified. This probe does not certify changing factors, clearing upstream state, postgain/nonfinite behavior, arbitrary rounding modes, device execution, CPU savings or listening fidelity. A whole-engine certificate must include all upstream state, pending delays, automation and zero-preserving nonlinear/control conditions. Existing 8 kHz Color, startup and frequency-response failures remain.

Run the exact retained command from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/057/run.py
```

The private actual DSP Lab tree is `/private/tmp/fatstack-r4-057/dsp-lab`, copied from the corrected baseline. `dsp-lab.patch` reconstructs its code and contract additions; `setup.py` retains the initial mutation recipe. `LOCK.json` froze probe, code, coefficients, objects and policies before execution. A documentation-only patch addition happened after execution and is explicitly distinguished in `result.json`. `commands.json`, policy records and final artifact hashes retain evidence. No clocks, Git/network/device/production/shared-source changes, dense arrays or background jobs remain.
