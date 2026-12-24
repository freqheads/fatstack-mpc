# Private proposal: route ownership and frame readiness

`RouteLedger<Routes,Channels>` is a bounded allocation-free single-audio-thread
bookkeeper. Route IDs are opaque integers below Routes, dimensions are 1..32.
The plugin owns native/oversampled route mapping, coefficients, signal histories,
plan compatibility, actual warmup, latency policy, fade arithmetic and fade clock.
The ledger owns current/previous/pending route IDs and per-channel proof masks.
It never reads or alters audio, filter state, gain, post gain or a control clock.

`reset(route,epoch)` aborts partial frames, clears all evidence and assigns all
route IDs. Invalid route returns false without mutation. The caller supplies a
new epoch after every signal-state reset; resetting with a reused epoch cannot
protect against old proofs carrying that same epoch.

`begin(request,fading,unsafe,safety,epoch,frame)` returns an Action. It fails
without mutation for an already open frame, invalid IDs, or wrong epoch. Call
once per base-rate frame before rendering. `fading` is the caller's current
clock state. Pending requests do not replace current/previous during a fade.
An idle changed request emits startFade and asks to warm the new current route.
Unsafe forces current/previous/pending to safety and emits cancelFade; warming
is requested unless the safety lane is already live as current or fading
previous. This is policy supplied explicitly by the caller, not a quality
certificate. Different ceiling actions belong in the consumer adapter.

Action.required is the union of current and, while fading, previous. Even the
first zero-weight frame requires both routes: arithmetic endpoints belong to
the fade operator, not this bookkeeper. Duplicate routes need rendering once.
Every begin clears every ready mask. `submit(route,channel,epoch,frame)` records
that the caller produced this frame's output after honoring warm actions;
wrong tags/IDs and inactive routes reject. `finish()` succeeds only when every
required route has all channels, then closes the frame. An unsuccessful finish
retains partial evidence so the missing channels can be submitted. The caller
advances its fade clock once after a successful finish, not per channel.

There are no allocations, exceptions, synchronization, duration units, signal
arithmetic or algorithmic latency. Begin/submit are O(1); finish is O(Routes).
Unsigned epoch/frame wrap, fabricated readiness, warmup correctness, duplicate
same-tag submission, monotonically increasing frames and truthful fading are
caller responsibilities. A missing proof prevents completion; it does not
supply fallback audio. No output buffer ownership or DSP-state equivalence is
proved by readiness. Caller storage remains live and immutable until finished.

Run `examples/route_ledger.cpp` with this tree's include directory. The independent
oracle owns an explicit seven-frame from/to FSM and compares all actions across
callback partitions 1/37/128/511. This does not validate a complete consumer.
