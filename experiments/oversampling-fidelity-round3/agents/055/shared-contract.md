# Private DSP Lab diagnostic proposal

`template<class V> void inspectSignalState(V&& visitor)` is staged privately in
CmsisFirF32, PolyphaseFirF32, BoundedSparseComposition and SparseEventDecimator.
It visits mutable float storage by lvalue reference, including allocated CMSIS
padding, polyphase scratch and sparse pending/base/history/linear filter state.
It does not visit coefficients, counters, pointers or configuration. Traversal
order is implementation-defined. Caller must serialize with configure/reset/
process; no allocation occurs in traversal, visitor exceptions propagate, and
visitors must not reconfigure storage or retain references beyond reconfiguration.
Ordinary read visitors preserve state/arithmetic/latency. Mutation intentionally
invalidates numerical-state assumptions and is only for private negative controls.

The runnable probe demonstrates finite checking and poison injection. Reset must
restore the visited filter/sparse storage to finite zero. This is diagnostic
infrastructure only, not a nonfinite remediation policy or public dependency API.
Existing private DSP Lab provenance SHA256/write_json functions are reused.
