# Biased analytic softclip interval proposal

`BiasedClipInterval biasedClipInterval(double bias, double radius, double knee) noexcept` returns a diagnostic interval for `analyticSoftclip(bias + d, knee)` for `abs(d) <= radius`. Inputs/output are unitless linear amplitude. Knee is fixed throughout this interval, finite, `0 <= knee < 1`, and span at least 1e-6. Radius is finite/nonnegative; `abs(bias)+radius <= 16`. Invalid input returns `valid=false`; no fallback processing, allocation, state, latency or ownership transfer occurs.

For ideal real tanh softclip, derivative is 1 in the linear region and sech²((abs(x)-knee)/(1-knee)) outside. Let nearest=max(0,abs(bias)-radius). If nearest crosses the knee use L=1; otherwise sech²(u)<=min(1,4exp(-2u)) supplies an interval-wide upper derivative bound. Extreme u>350 falls back to L=1 to avoid underflowing a conservative bound. The mean value theorem gives f(bias)±L*radius. This explicitly keeps DC bias and the crossing-knee domain; the derivative only at bias is NOT a bound on the entire interval.

The implementation uses standard double libm and a fixed 64-epsilon diagnostic allowance. This is not formal outward-rounded interval arithmetic, a Float LUT/Hermite bound, a CMSIS/filter alias bound, a changing-knee certificate or a factor selector. It makes no audio, CPU, listening, hardware or full-plugin claim. Invalid/nonfinite cases are rejected instead of modeling production sanitization. No existing plugin/API is modified.

Runnable example/probe: worker034 probe.cpp, compiled against this actual private tree; use both contraction-off/no-fast-math and SDK-default wrapper policies. Counterexample: center-only derivative can underbound an interval crossing toward the knee even when input slope/crest is small.
