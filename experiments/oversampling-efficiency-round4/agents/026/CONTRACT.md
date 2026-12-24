# RevisionValueCache private proposal

`RevisionValueCache<T,Capacity>::getOrCompute(uint64_t frame,uint64_t revision,Compute)` returns a copied cached T, computing only if the slot is invalid or either exact key differs. Capacity is positive and fixed; modulo selects a slot, never establishes equality. `reset()` invalidates all entries. Construction allocates nothing; calls allocate nothing internally. Compute may allocate/throw; it executes before modifying the entry, leaving a valid old entry on exception. Storage is owned by the object; callers own the compute source. Not thread safe. No signal latency or arithmetic is introduced; T copying preserves its language semantics.

A key must identify an immutable source snapshot until reset or replacement. Callers must increment revision whenever any contributing source changes under a reused frame, including gain, knee, flags or input. Revision wrap/reuse while an old matching key remains is prohibited unless reset. Absolute frame wrap is safe only if the pair cannot alias a live entry; reset at epoch boundaries. This is not a content hash and detects no unannounced source mutations. It does not synchronize writers.

Immutable captured audio frames can use a constant revision. Per-frame capture already stores delayed gain: multiplying cached complete output by current gain or multiplying it again violates the consumer contract. This proposal adds no reason to mutate Fatstack's committed frames, and establishes no performance improvement over the simpler frame-tagged cache.

Runnable plugin-specific example: the retained worker026 probe compiles this header from an actual private DSP Lab tree against unchanged Fatstack dynamics helpers; it is not a packaged/published shared API or whole-consumer qualification.
