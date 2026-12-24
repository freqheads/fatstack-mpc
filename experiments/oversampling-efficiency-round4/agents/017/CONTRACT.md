# Ordered split-ring views (private proposal)

`bool ringSpans<Capacity>(uint64_t start, size_t count, array<RingSpan,2>& out) noexcept` returns chronological physical offsets and sample counts. Capacity is a compile-time positive power of two. `count` is in frames and must not exceed Capacity. At most two spans are nonempty; empty reads return two zero spans. Iterate the first then the second, without reordering sample arithmetic.

This API owns no storage. The caller keeps the ring alive and prevents concurrent mutation. No allocation, reset state, interpolation, latency or audio arithmetic exists in this view. Overwritten or not-yet-written logical history cannot be detected; callers must prove availability or initialize startup padding. Unsigned logical-index wrap intentionally follows power-of-two masking. Invalid counts return false with the output unchanged. The method has no exceptions. It does not validate plugin clock, control or FIR state semantics.

Example: `std::array<RingSpan,2> spans; if (ringSpans<128>(125,8,spans)) for (auto s:spans) for (size_t i=0;i<s.count;++i) consume(history[s.offset+i]);` visits125,126,127,0,1,2,3,4 in that order. One ring mask replaces eight source masks. CPU benefit is unmeasured; compiler loop optimization may already remove modulo/mask overhead. Split branches, count setup and code size can cost more for tiny ranges.
