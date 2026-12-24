# Private DSP Lab proposal: TaggedValueCache

`dsp_lab::runtime::TaggedValueCache<T, Capacity>` is a fixed-capacity, direct-mapped, caller-keyed memoization cache. `Capacity` must be positive; keys are unsigned 64-bit, unitless identity tokens, not timestamps with ordering requirements.

`T getOrCompute(uint64_t key, Compute&& compute)` returns the retained value if the slot's key is valid and equal; otherwise it calls `compute()` exactly once, stores its returned value and publishes the tag. Collisions evict; no dynamic allocation, locking or hidden arithmetic is performed by the cache. `T` and callable determine copy/arithmetic/exception behavior. The proposal does not alter floating-point policy or merge signed zeros. The caller must keep the meaning of a key immutable until `reset()` or collision eviction. Keys alone cannot detect source mutation.

`void reset() noexcept` invalidates every slot without changing caller data. A new cache has no valid slots. Cache ownership is local to one thread; concurrent access requires caller synchronization. Copies have normal C++ value semantics, including cached values. There is no audio latency; execution/storage overhead is unmeasured. Example: `TaggedValueCache<float,128> c; float y=c.getOrCompute(frame,[&]{ return expensiveNativeOutput(); }); c.reset();`.

Apply `dsp-lab.patch` to the private DSP Lab copy and compile `test.cpp` against its include directory. The standalone probe uses no plugin name or policy. Fatstack alone chooses delayed-frame identity, topology, gain expression and acceptance. This is an unpublished proposal, not an installed pin or production API.
