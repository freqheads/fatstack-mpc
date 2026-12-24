# Worker 004: current kernel-matched baselines

The private current fixed and adaptive SDK builds use worker 002's guarded
source and the sole consolidated worker 001 shared include tree. All four
fixed factors are selected through the same SDK library and existing factor
parameter. Separate file copies would not create different kernels.

`/private/tmp/fatstack-r3-004/fixed.dylib` is the fixed baseline for host policies
`1x`, `2x`, `4x`, `8x`. `/private/tmp/fatstack-r3-004/adaptive.dylib` is its
matched adaptive comparison. Recheck the recorded dependency/binary hashes
before subsequent measurements because these are private staged artifacts.

All 60 complete original-record comparisons pass retained same-factor screens:
five profiles, callbacks 37/128/511 and four factors at 48 kHz, with control
events, startup, silence, partial final callbacks and tails. Both canonical
variants are word-exact to worker 002's corresponding builds across those
60 records each. The 15 fixed 1x and 15 adaptive 1x records are word-exact to
released 1x. No gain/delay fitting, normalization or trimming was applied.
These screens do not establish better fidelity than 1x.

Both SDK executables pass actual chunk dispatch and legacy automation tests
(12,288 released-chunk audio words each, zero unequal), ceiling checks and
counter guards. Eight direct island forced-route cases pass: fixed stays on
routes 0/1/2/3; adaptive moves from quiet routes 0/4/5/6 to hot routes 0/1/2/3.
Routes 4/5/6 are the fused linear paths corresponding to factors 2/4/8, rather
than a numerical reduction of the selected ceiling. All checked routes remain
within the selected ceiling and all checked outputs are finite.

The fixed build compiles out automatic detection while retaining current
CMSIS Float32 kernels, nonlinear clip policy, controls, history and output
processing. A later serial whole-callback comparison therefore separates this
kernel update from the older F64 baseline. Adaptive total cost must include its
detector, replay, transitions and alternate paths; no estimated controller cost
should be subtracted. Released 1x remains necessary because fixed island 1x
still performs capture/history/copy work. This worker made no CPU measurements.

Run with the campaign Python: `python agents/004/run.py`, followed by
`python agents/004/routes.py`, from the campaign directory, or pass the actual
script paths from repository root. `cases.json` retains every scalar screen;
`result.json` retains commands, SDK/forced-route outputs and dependency hashes.
The initial executable-launch recipe retained `-shared` accidentally; the
historical failure and correction are retained in `harness-first-failure.json`.
It did not change kernel arithmetic or a comparison threshold.

This is bounded native macOS qualification. Existing near-knee callback
partition failures, upstream compressor/reference limitations, product latency
qualification, package installation and actual MPC/listening acceptance remain
separate gates. There are no production, dependency-pin or UI changes here.
