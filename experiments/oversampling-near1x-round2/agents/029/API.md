Private DSP Lab proposal: `experimental_minimum_phase.minimum_phase_fir(coefficients, *, n_fft=65536)`.

An offline, allocation-owning float64 SciPy homomorphic same-length FIR conversion.
Input must be finite one-dimensional real taps, >=3, nonzero DC; FFT count integer
>=16 times tap count. Output DC equals input DC. Invalid input raises ValueError.
The approximate magnitude is retained; phase and frequency-dependent group delay
change. No processing latency or real-time guarantee. SciPy imports lazily.

`run.py` reconstructs the private shared proposal from its retained patch if absent,
compiles the thin Fatstack filter/clipper adapter against installed shared FIRs,
and executes six API checks plus eighteen complete-record chunk1/37 checks.
The shared unit test proposal is retained separately in `shared-tests.patch`.
The native candidate is isolated, constant-knee and not full-wrapper qualified.
