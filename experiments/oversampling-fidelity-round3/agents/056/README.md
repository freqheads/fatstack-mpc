# 056: 44.1 kHz partition failure localization

The frozen 054 witnesses reproduce byte-identically. First divergence is at frame zero in the second high-pass stage, before limiter observer/island/delay. The first high-pass stage outputs match. The constructor-rate high-pass coefficient ramp attenuates their first sample below the activity boundary. Chunk-wide activity detection wakes the second stage for a 37-frame callback but leaves it sleeping for the first scalar callback, changing ramp/filter state. Later stages inherit the difference.

The actual released dylib, released source and guarded-default fixed 1x produce identical dense witnesses (partition residual peak 1.977104187). BALANCED dynamic ceilings retain 054's 2.091169834 peak. Thus this is not uniquely an adaptive graph regression.

Preparing first, then sending a no-op 44.1 kHz rate setter seeds final high-pass coefficients and removes both tested partition failures. A forced 48 kHz preparation/rate roundtrip also does so; mains off/on alone retains them. These controls change startup response and are not fixes. No patch changes processing behavior. Preserving released startup behavior and enforcing partition invariance conflict on this witness and need an explicit compatibility decision.

`run.py` compiles and executes private instrumentation using the frozen BALANCED sources copied to `/private/tmp/fatstack-r3-056/src`; `instrumentation.patch` retains its observer hooks. `analyze.py` captures first-layer scalar evidence and provenance. Raw arrays and binaries remain private. Full failures, commands and hashes are in `result.json`. No timings, hardware, quality-reference or production claim.
