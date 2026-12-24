# Worker 003: private ceiling controller and state feasibility

Implemented a private LimiterIsland controller variant only. `ceiling.patch` reconstructs it from the current staged header; `make.py` creates `/private/tmp/fatstack-swarm-003`, and `test.cpp` is the runnable correctness adapter. No production source or SDK changes.

Nonzero selections retain the existing bounded FIR history/replay mechanism: 2× stays2×; 4× uses2×/4×; 8× uses2×/8×. The safety bound and quarter-second hold are unchanged. Reset starts at the selected ceiling. A safety promotion uses that ceiling. A lower ceiling immediately warms/switches to its target and clears a crossfade whose prior branch exceeds the cap. This enforces both live branch bounds; abrupt handover still requires click/fidelity validation.

The native C++ adapter checked20 rate/ceiling cases across8/44.1/48/96/192kHz, silence hold, cold startup, nonlinear wake, rapid ceiling changes including Off, finite outputs, replay bounded to64 frames per switch, and impulse peak at32 frames for each nonzero ceiling. See evidence.json for actual counters. Off uses a zero legacy feed here, so no Off latency claim. This is scalar shared-FIR correctness evidence, not CMSIS/wrapper/hardware performance or fidelity evidence.

Internal state feasibility: distinguish construction origin from chunk content. A fresh instance with no chunk is adaptive-capable (default selection1×). A loaded chunk without a recognized internal marker must select the original full-core fixed graph, with unchanged parameter IDs/automation semantics. Marker0 retains that legacy behavior; marker1 selects the new adaptive graph. Reject unsupported versions without changing active state. Five C++ assertions cover these semantic decisions only.

**Blocker:** the existing graph selection is compile-time. A chunk marker alone cannot preserve old full-core sound in the limiter-only build. Runtime dual graph dispatch, bounded state ownership/handover, SDK extra-data serialization/roundtrip, old/new factory preset loading, failed-load rollback and automation tests are required. The private adapter deliberately does not pretend to implement this migration. New adaptive defaults must not be promoted using this controller alone.

No CPU measurements, generated audio, device operations, commits or branch changes. No subjective quality or1× improvement claim.
