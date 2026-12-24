# Private DSP Lab causal prefix mask

`CausalPrefixMask::scan(n, observe)` accepts 0–64 chronological observations.
The callback receives indices 0 through n−1 exactly once in order and returns
true for unsafe. It must read only the current and prior observations; it owns
its detector state. No pooled-span budget is supplied by this API. The caller
must not capture future-derived thresholds. This is an explicit precondition,
not a sandbox enforcing callback behavior.

The result owns a uint64 mask with bit i unsafe at observation i, count n,
and firstUnsafe equal to the earliest unsafe index or n when none. Empty spans
invoke no callbacks. Oversized spans throw before mutation. There is no heap
allocation, audio latency, hidden history or reset; reset the callback's owned
detector explicitly. Callback exceptions propagate and may leave its external
state partially advanced. No early termination: pending observation history
advances through the complete batch even when the earliest event is at zero.
Caller is responsible for mapping observation indices to delayed audio and
splitting control/reset events. This mask does not certify audio transparency.
