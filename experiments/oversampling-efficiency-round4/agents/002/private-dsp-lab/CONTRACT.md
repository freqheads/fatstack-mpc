# DeferredExtremaPair<A,B,N>

Header: `dsp_lab/runtime_deferred_extrema_pair.hpp`; dependency: existing `runtime_monotonic_window.hpp`. API: `reset()` and `push(A maximumInput, B minimumInput, bool independentNegative, bool allInputsFinite) -> Result { available, maximum, minimum }`.

Units are caller-defined and unchanged. N is a positive compile-time frame count. One call per chronological frame; no skipped calls or concurrent access. Object owns two extrema windows plusN pairs; no allocation, exceptions or additional signal latency. Reset discards all history/counters. Counters count elided observations, queue rebuilds, and paired queue insertions; they are not CPU estimates. State is not shared between channels, streams or rates without caller reset.

`independentNegative` is an explicit caller certificate that its downstream decision is false independently of window extrema. The class cannot validate this mathematical assertion. When `available=false`, caller MUST use that negative decision and MUST NOT read extrema as real values. When available, extrema match the original chronological queue at the current frame for finite ordered values. `allInputsFinite` must include all decision inputs, even an original channel discarded by a max expression. Nonfinite values force queue reconstruction and81-frame finite cooldown here; the underlying window contract is finite-only, so tested NaN agreement is a regression result, not a general semantic guarantee.

Caller retains arithmetic grouping, coefficient bounds and acceptance policy. Example: for an interpolation boundB>=0 and finite samplesL,R and kneeK, `max(abs(L),abs(R))*B >= min(1,K)*.98` proves the original conservative window predicate cannot hold. Preserve exact original `<` and negation grouping instead of reordering arithmetic. This is a detector shortcut, not a signal-processing transform.

The runnable `probe.cpp` contrasts it with existing shared MonotonicWindow APIs. Integration must account for pre-observation and reset/rate-change histories; copying the plugin's delayed history is insufficient. Rebuild work may dominate saved pushes; no performance guarantee exists.
