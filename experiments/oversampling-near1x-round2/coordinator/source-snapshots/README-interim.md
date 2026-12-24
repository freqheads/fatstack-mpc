# Oversampling near 1× CPU: second 100-agent round

This continues the [first 100-agent evaluation](../adaptive-ceiling-swarm/README.md).
That study and the preceding opt-in prototypes were merged and pushed to main
at `047ce3869da08f6ff536486acb15ace0867f4a29` before this round started. Both
GitHub CI runs for that commit passed.

## Interim measurement checkpoint

At a safe checkpoint, all active workers finished and the coordinator held new
builds/renders. The root then ran three alternating pairs per comparison on
native Apple ARM64 macOS, at 48 kHz / 128-frame callbacks, with an 8× request.
These are whole-callback process-CPU ratios against **released 1×**, including
detection, history, replay, transitions and dispatch; setup is outside the clock.
Auto Gain is off, Mix is 100%, Output trim is 0 dB. The two original inputs are
retained from the prior campaign; this is exploratory, not a prospective test.

| Candidate | Quiet bass | Busy transients |
| --- | ---: | ---: |
| Previous Auto | 1.648× | 3.397× |
| Previous fused-linear candidate | 1.274× | 3.340× |
| Full scalar Float32 resampling | 1.597× | 3.363× |
| Full CMSIS Float32 resampling | 1.270× | 2.051× |
| Integrated CMSIS / ceilings / state | 1.134× | 2.007× |
| Integrated CMSIS / lookup / ceilings / state | 1.120× | 1.902× |

All 26 matching-input records (13 candidates × two inputs) pass the current
same-topology fixed-8× engineering screens. These are reused inputs, not 26
independent listening trials. The [raw pairs](coordinator/results/interim-cpu.json)
and [whole-record scores](coordinator/results/interim-quality.json) retain every
candidate, including changes that did not improve CPU. No threshold was changed.
Workers resumed immediately afterward. General near-1× CPU, actual MPC
performance and listening acceptance remain unestablished.

## Direction and scope

This round prioritizes nonlinear processing cost: full Float32/CMSIS resampling,
tanh evaluation, multistage filters, validated saturation shortcuts and integrated
ceilings/state. New filter/topology objectives are declared separately from
preserving the old fixed-8× response; old failures are retained. A better-passband
offline clipper reference and actual limiter-input capture address part of the
prior reference bias, with explicit latency and remaining model limits.

The goal is higher fidelity with oversampling at total cost close to released
1×. Selected 2×/4×/8× should be adaptive ceilings without another toggle, while
existing projects retain their original fixed processing and 17 parameter IDs.
No numeric CPU cutoff or hearing threshold was approved. Numerical screens,
functional correctness, listening and actual MPC execution remain separate.
No device installation or restart is part of this evaluation.

[100 assigned questions](tasks.json) cover mechanisms, integration,
falsification, replication and audits. This is not 100 independent algorithms
or listening trials. Three initial workers and worker 100's 96 children make
100 actual agents, excluding the root. Exact canonical launch names are retained
in [the root log](launches.json) and [the child log](agents/100/launches.json).
Four available slots require bounded batches. Unstarted task 043 was
prospectively amended after the interim results to test SIMD block clipping;
its original question, reason and timestamp remain in the task manifest.

The SDK, production files and shared DSP Lab checkout stay unchanged. Reusable
infrastructure/kernels belong in private DSP Lab proposals with API documentation,
contracts and patches. Fatstack retains topology, control/state semantics and
acceptance criteria. Audio and binaries stay local. Final serial comparisons
will follow the remaining workers and retain direct released-1× / fixed-factor
baselines, transition costs, failures and qualification limits.
