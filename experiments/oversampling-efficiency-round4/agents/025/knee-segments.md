# Local knee transition segments

`KneeSegments<Getter>(get,count)` returns maximal constant-positive-finite or
transition runs with base-frame half-open indices. Getter supplies count+1
stable Float values; count can be zero. No allocation, ownership, reset state,
latency or persistent cache exists. A new iterator is required after any source
mutation, reset, ring-epoch change or new block. Caller maps ring indices.

`renderKneeSegments(get,count,factor,out,constantFrames)` writes count*factor
Float words into caller capacity. factor must be nonzero and dimensions must
fit size_t. It returns the run count and optionally increments a caller counter.
No bounds checking is added. Positive finite identical endpoints emit that exact
Float. All other intervals retain `float(double(a)+(double(b)-a)*double(phase)/factor)`.
This deliberately excludes zero, negative, nonfinite endpoints from shortcuts.
NaN payload behavior remains compiler-specific; compare within numerical policy.

This changes local timeline execution, not shared persistent constant history or
ramp caching. A whole-render constant-positive fast clipper can still be cheaper.
The helper does not select a clipper, change interpolation policy or establish
full-consumer equivalence. Iterator scanning and branches add work. No CPU claim.

Example: `renderKneeSegments([&](size_t n){return knee[n];}, frames, 4, output);`
