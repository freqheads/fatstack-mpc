# ConstantRunRing proposal

`ConstantRunRing<T,Capacity>` stores chronological scalar metadata. `append(value)`
assigns monotonically increasing zero-based sample indices. `reset()` invalidates
all entries and restarts indexing. `positiveFiniteConstant(first,last,value)`
accepts inclusive endpoints and returns true only for a complete retained run
whose first value is finite and strictly positive. It writes `value` only on
success. Equality uses the native `==` operation; no interpolation is performed.
NaN/Inf/zero/negative runs are rejected. Signed zero cannot pass positivity.

Storage is fixed, caller-owned, allocation-free; methods throw no intentional
exceptions. Capacity must be positive. Caller must reset before uint64 index
wrap. Append chronology cannot skip indices; missing history must be appended
explicitly. Startup padding is an adapter responsibility. Queries beyond stored
capacity, into the future or into stale generations fail closed. This mechanism
adds no audio delay; timing belongs to the adapter. No thread synchronization.

Fatstack adapter proposal: append each captured knee exactly once along with its
committed history frame; seed 128 default `.9f` knees after reset and translate
absolute history times by +128. Query `[start-16,start+count-16]`, inclusive,
instead of scanning `count+1` knees. Retain the original ramp expression on false.
Apply only after whole-consumer/reset/warm-replay chronology qualification.
