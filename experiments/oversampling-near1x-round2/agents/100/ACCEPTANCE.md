# Final independent acceptance audit

The study finds useful native CPU reductions but does **not** establish consistently higher fidelity over 1× at total CPU close to released 1×. No candidate is promoted. No numerical CPU or hearing cutoff was approved.

## Actual accounting

Exactly 96 distinct children 004–099 completed. Three initial workers plus worker 100 plus those 96 children make 100 actual workers, excluding root. These are experiments, replications, audits and measurement preparation, not 100 algorithms or independent votes. Exact tool-returned names and final statuses are in `launches.json`; the complete table is in `WORKERS.md`.

## Final native cost

The root ran serial paired timings after all workers stopped. The tournament has 110 comparisons with 3 alternating pairs each. The finalists matrix has 400 comparisons with 4 pairs each: 2 candidates × 5 profiles × 2 callback sizes × 4 ceilings × 5 baselines. All 110 tournament and 80 finalist complete-record preservation screens pass. The repeated combinations are not independent input examples.

The table gives the median of the 128/511-frame CPU ratios at 48 kHz and an 8× ceiling, normalized to released 1×. Detector, history, replay, transitions and dispatch count. Setup is outside timing.

| Candidate | Quiet bass | Busy transients | Quiet→hot | Silence/wake | Added mono-hot |
| --- | ---: | ---: | ---: | ---: | ---: |
| output_copy | 1.155× | 1.726× | 1.734× | 1.473× | 1.415× |
| uniform_clip | 1.178× | 1.683× | 1.685× | 1.477× | 1.411× |

At a 2× ceiling, the profile medians range from 1.154× to 1.269×; at explicit 1×, bookkeeping overhead ranges from 1.015× to 1.092×. These are native measurements, not MPC CPU-meter percentages. Stronger reductions against old 8× alone would not satisfy the user objective.

The direct fixed 1×/2×/4×/8× baselines are the previous Float64 limiter-island implementation. They are neither kernel-matched optimized fixed variants nor released full-core oversampled factors. Therefore their ratios cannot isolate adaptation from kernel/backend costs. Released 1× is the primary total-cost anchor.

## Quality evidence

Worker 086 retains all 20 old same-factor preservation passes but finds only busy transients improve RMS against the improved long-reference projection (+1.906 dB). Quiet bass worsens 3.955 dB, quiet→hot 0.190 dB, and silence/wake 3.766 dB. Consistent improvement over 1× is unproven. This is not a universal inferiority or hearing judgment.

The reference intentionally has different cutoff/support, 128-frame delay and passband. Its analytically declared 96-frame padding against the 32-frame product is not fitted alignment or changed product latency. It consumes actual captured limiter streams and retains upstream compressor/filter aliases. Dynamic 64×/128× convergence is self-consistency, not an independent full-plugin oracle. Fourier/harmonic-retention checks independently show how the old filter suppresses desired HF content; reduced folded energy alone can reward attenuation.

## Callback observations

Seven libraries each ran 1500 measured callbacks after a warmed cyclic schedule. Output_copy observed median 17.375 µs, p99 32.668 µs and maximum 101.417 µs. Uniform_clip observed median 17.875 µs, p99 29.085 µs and maximum 43.583 µs. Raw vectors remain local and hashed. This is one serial run per library, not paired speed evidence or a worst-case MPC deadline guarantee. Warmup outputs are excluded; complete cold records remain separate.

## Remaining acceptance gates

- Worker 058 retains nine near-knee 37-versus 128 callback screen failures across parent and new variants; no new-backend cause is established.
- Shared proposal consolidation is unfinished. Worker 081 finds conflicts; worker 096 reconstructs only a selected compatible uniform subset and explicitly excludes the 056/065 conflict. A wheel/full-suite/published-pin claim is unsupported.
- Worker 087 shows current production default audio/UI unchanged but private bounded-proxy/uniform compiled-out builds fail unguarded references. No promotion can assume default-build compatibility.
- Worker 099 finds reporting gaps around missing-library preflight and null runtime stderr. The final selected root records were checked complete and contain no FAILURE.json.
- Native sample equality does not prove floating-point exception/trap equivalence when work is skipped.
- ARM 32/ARM 64 compile/link success does not establish target execution, sound parity or device CPU. Controlled listening and actual MPC qualification remain absent.

Numerical screens, functional correctness, native CPU, hardware and listening are separate claims. The result remains a research study with useful mechanisms and retained failures, not a production or device recommendation.
