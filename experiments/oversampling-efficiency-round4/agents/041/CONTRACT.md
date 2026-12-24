# Reset-generation memo cache (private proposal)

`ResetGenerationValueCache<T, Capacity, Generation=uint64_t>` memoizes values,
not audio history. Capacity is positive and Generation is unsigned non-bool.
`getOrCompute(uint64_t frame, uint64_t sourceEpoch, Compute)` returns a value
copy and computes once on a miss. Keys and epochs are unitless identities.
The active source epoch describes immutable frame-to-value mappings. Changing
it invalidates all previous entries, including an epoch revisited later.
Frame wrap is valid only with a changed source epoch or explicit reset;
unobserved epoch aliasing/source mutation cannot be detected. A uint64 frame
maximum followed by zero has ordinary equality/collision semantics.

`reset()` invalidates cached values without clearing T storage. Generations
start at 1; zero means invalid. Generation exhaustion scrubs every slot tag
before reusing 1. Ordinary reset and source changes are O(1); rollover is
O(Capacity). Storage is fixed, no allocation/locks, no audio latency, no FP
arithmetic imposed. T/callable copies and exceptions remain caller-defined;
failed computation never publishes a new entry tag. Single-thread ownership;
no concurrent or reentrant cache access. Copying copies the complete cache.
No pointer/reference to a cached slot is exported. Nothing promises CPU gains.

Example: `ResetGenerationValueCache<float,128> c; auto y=c.getOrCompute(frame,
streamEpoch,[&]{return expensiveValue();}); c.reset();`.

Compile the consumer's standalone probe against this actual private source
tree include directory. The uint8 generation instantiation is deliberately
used to execute rollover in bounded tests; the production default is uint64.
This proposal is not installed or adopted by any plugin. Existing explicitly
cleared 003/026 caches and root nativeValid history already invalidate reset.
