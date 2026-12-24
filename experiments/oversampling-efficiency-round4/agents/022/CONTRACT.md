# PreparedCeilingBank<Path,N>

prepareThrough(count,builder) prepares missing paths [0,count) outside the audio callback. Indices and count are dimensionless; Fatstack maps indices 0/1/2 to factors 2/4/8. Builder returns unique ownership and may allocate or throw. Existing path state and selection are retained; earlier successful additions remain if a later builder fails. A null result or count>N returns false. Builder exceptions propagate. No internal thread synchronization: caller serializes preparation/selection/process/reset. All ownership ends with the bank. Construction creates no Path objects, though fixed pointer storage is present.

select(index) returns false for an invalid/unprepared factor and preserves the preceding selection. It performs no setup, allocation, reset, warmup or crossfade. get and selected expose nonowning pointers, stable until bank destruction. reset calls reset() on prepared paths; Path::reset must be noexcept/nonallocating. Bank move/copy are governed by unique_ptr ownership; no plugin-specific topology or coefficients enter the generic API. The bank adds no audio latency. Caller owns state handover, warming, routes and failure policy.

This is deliberately a two-phase setup contract. An unannounced rise to an unprepared ceiling cannot be supported transparently: caller must preflight outside audio or retain an already-prepared fallback. Arbitrary sample-accurate automation requires all possible paths preprepared. Allocation reduction at low ceilings is not a hot CPU reduction.

Example: PreparedCeilingBank<MyPath,3> bank; bank.prepareThrough(1, builder); bank.select(0); // 2x. A later outside-callback prepareThrough(3,builder) permits select(2) at 8x without callback allocation. Never call prepareThrough from the audio callback.
