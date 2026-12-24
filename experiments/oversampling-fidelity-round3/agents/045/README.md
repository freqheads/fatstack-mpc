# Worker 045: permit-only settled linear spans

Private candidate `/private/tmp/fatstack-r3-045` derives from worker 033. A
settled native route may skip the monotonic queues for at most 64 frames only
when its hold has completed, no fade or pending observation exists, and a
conservative peak/minimum-knee bound over the past 80 frames plus the entire
proposed span proves every constituent 81-frame window linear. A failed bound
only selects the original causal planner; it never forces an upshift using a
future block peak. Nonfinite inputs decline the certificate. Rate changes and
ceiling changes flush dirty windows; reset discards them. A fallback rebuilds
the exact last 80 samples before observing the current sample. The certificate
advances safeFrames by the span length and leaves rendering and history order
unchanged. This is plugin-specific routing policy using existing DSP Lab
kernels/window APIs; no new reusable infrastructure or shared API was added.

All 48 full plugin records match worker 033 byte for byte across four inherited
workloads, selected 1/2/4/8, automation, 37/511 and varying callbacks. All nine
frozen future-onset pairs match completely with no changed prefix. The SDK
correctness test passes. The independent worker-023 timeline oracle passes
165 cases: the original 75 plus three span-boundary hazard cases and late
reset/rate/ceiling events, at five rates and three callback schedules. These
runs exercise 9,942 certified frames and 47 rebuilds; they produce zero route,
request, fade or base-route latency mismatches.

Actual monotonic-window pushes (both queues combined) decrease from 144,026 to
97,080 on quiet bass and from 403,226 to 150,234 on silence/wake. Busy transients
and quiet-to-hot retain 144,026 pushes. All instrumented parent/candidate output
hashes match. Counter binaries are separate from the uninstrumented candidate.
The certificate still scans history and current frames, and a failed
certificate adds work. These counts establish no CPU speed result.

Run `run.py` then `count.py` with the campaign Python environment. The patch,
commands, source/dependency/binary/input hashes, complete cases and limitations
are retained in `result.json`. Original source/shared checkouts, production,
pins, devices and prior studies were untouched. No timing, hardware, listening,
quality-over-1x or universal correctness claim is made. The prescribed
round-three `coordinator/NEXT_STEPS.md` was absent; its round-two counterpart,
round-two README and round-three acceptance document were read.
