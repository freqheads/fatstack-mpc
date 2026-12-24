# Tagged actual-native-output cache

The implemented private derivative preserves **32/32 complete stereo comparisons exactly**: four existing workloads, 1×/2×/4×/8× ceilings, 48 kHz, 37-frame callbacks, automation, and independently rebuilt contraction-off and SDK-default wrapper controls from worker001. The reference vendor objects remain unchanged. This is preservation evidence, not improved fidelity or CPU evidence.

`Frame.legacy` cannot simply replace `value()` computation: `FatstackCore.h` deliberately substitutes `copysign(1)` for hot native limiter results when the island observer is present. The proposal therefore memoizes the actual unchanged clipping/postgain/output-gain expression lazily at `value()` with an absolute delayed-frame tag. Each stereo channel owns its cache; reset clears validity and ring collisions recompute. FIR output retains its separate unconditional −0.1 dB gain.

The unit probe confirms one compute for repeated keys, signed-zero words, slot-collision recomputation, reset invalidation and the unsigned boundary. Its negative control demonstrates that changing source data under an unchanged key returns stale output; callers must honor immutability. Fatstack commits history before reads and tags by absolute frame, with reset invalidation.

This can avoid duplicate native evaluations when two native routes request the same delayed frame, but no real-workload hit count or CPU saving is claimed. It adds cache storage and a lookup; ordinary single-route frames may lose. No integration recommendation follows.

Run with the pinned interpreter: `python experiments/oversampling-efficiency-round4/agents/003/probe.py`. The script requires its fresh owned stage; change to a new derivative directory for another run. `fatstack.patch` applies to the corrected baseline, and `dsp-lab.patch` adds the private reusable header. `LOCK.json` predates successful outputs. `attempt1-*` preserve a missing-libc++-include compiler failure; `attempt2-interrupted-LOCK.json` preserves the retry stopped by a one-second tool timeout before a completed report. The successful fresh retry uses the existing macOS include recipe.

No CPU clocks, target execution, device work, production changes or descendant agents. Known 8 kHz Color, 44.1 kHz startup and full-chain-reference failures remain outside this bounded cohort. No jobs remain.
