# Worker 033: single-observation causal planner

Private stage `/private/tmp/fatstack-r3-033` derives from the finished causal
compact stage. The plugin-specific planner advances the real detector windows
once, caches each linear/request decision and applies it at the original render
boundary. A single lookahead observation at a changed request stays local to the
capture and is consumed exactly once by the next span. No observation survives a
callback, reset or ceiling change. Original maximum-64 and existing-fade span
boundaries, safety warm-up before history writes, decision math and rendering
order remain. No shared API or generic mechanism was added.

All 48 complete records match the parent byte for byte: four original workloads,
fixed 37/511 and varying 1–127 callbacks, selected 1/2/4/8 and automation enabled.
All nine frozen future-onset input pairs match both complete parent records and
have no changed output before onset. The existing SDK correctness executable
passes. These observations do not prove every possible state or callback path.

Actual instrumented monotonic-window calls, summed across peak and knee, show
exactly two pushes per frame and zero copies in the candidate. For each 72,013
frame case, the parent performs 288,052–288,056 pushes and 2,252–2,258 copies;
the candidate performs 144,026 pushes. For 201,613 silence/wake frames the parent
performs 806,456 pushes and 6,308 copies; the candidate performs 403,226 pushes.
Instrumented parent/candidate output hashes also match. These are actual call
counts, including speculative boundary observations, rather than route estimates.
Counter builds are separate private artifacts; untouched candidate builds remain
available for later paired clocks. No speed claim is established.

From the repository root, run `run.py` and then `count.py` with the campaign
Python environment. `planner.patch`, source/binary/dependency/input hashes,
commands, scalar counts and failures are in the adjacent artifacts/result.
No production, pins, device, network, Git or timing changes were made. Existing
filter/fidelity limitations remain; no hardware or listening acceptance is claimed.
The first build was terminated by the tool's 1-second timeout; the complete
rerun succeeded. The initially requested round-three coordinator/NEXT_STEPS.md
was absent; the round-two README and round-three acceptance/worker contract
were read instead.
