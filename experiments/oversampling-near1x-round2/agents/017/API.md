# Private DSP Lab proposal: exact-zero FIR block elision

`dsp_lab::runtime::FirF32::processElideZeros(const float* input, float* output, size_t count) noexcept -> bool`

Uses the existing FirF32 configuration, newest-first coefficients, stride, capacity,
state ownership and reset/reserve methods. Inputs and outputs have the same units
as existing `process`; consumes the entire input and emits `count/stride` samples.
No processing allocation, extra latency, or externally owned state. The complete
retained input history and current input must be numerically zero before FIR
arithmetic is skipped; every coefficient must be finite. Otherwise calls the
original ordered-MAC process. Invalid configuration/count/pointers return false
with no state update; zero count succeeds. The finite-coefficient scan remains
inside processing in this conservative prototype; no CPU saving is claimed.

Elision copies original signed-zero input bytes into history exactly as ordinary
processing does, emits positive zero, and advances history with the same memmove.
Exact positive-zero output assumes IEEE Float, round-to-nearest and no change to
production FP flags. Nonfinite inputs fall through to the ordinary path. Changing
rounding policy is outside the contract. No tail is discarded; a current-zero
block alone cannot certify a zero output.

`run.py` reconstructs the private shared header, native behavioral contract and
full wrapper candidates, including 1,920 entry/tail/wake/reset/reserve checks
with and without ASan/UBSan. The 634 unsafe current-only counterexamples are
retained. These generic checks are not a whole-plugin fidelity oracle.

The Fatstack adapter is explicitly the changed residual topology, not an original
8x replacement. Worker002's high-frequency missed-clipping rejection still applies.
