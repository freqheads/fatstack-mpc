# Worker 078: topology and CPU denominator audit

Completed a read-only audit and recomputed 80 retained comparison records (240 raw pairs), covering parent quiet bass and busy transients, all selected 1×/2×/4×/8× ceilings, and released1x plus optimized fixed1×/2×/4×/8× denominators in both historical and supplemental scopes. Largest difference from recorded ratios: 2.22e-16; paired reduction medians also agree. This is recomputation, not new timing.

Concrete wrong-denominator negative: selected8× quiet bass saves 33.4008% versus optimized fixed8× in the historical host, yet costs 1.04829× released1×. Supplemental prepacked numbers are 33.4154% and 1.10191×. These are separate paired runs; dividing their medians is not a new direct baseline measurement. Selected1× results are plumbing cost comparisons, not oversampling quality wins.

The source map confirms that the experimental graph runs the common core at base rate and resamples the limiter path. The released engine prepares and processes the full core at the selected high rate. Accordingly the audited records have a direct released1× anchor only: their fixed2×/4×/8× controls cannot be relabeled released full-core factors. Direct released2×/4×/8× CPU anchors remain a gap in these matrices.

Historical clocks include deinterleaving, peak scanning, plugin processing and mode accounting. Supplemental clocks include prepacked plugin processing and cursor movement. Both retain all plugin detector/history/transition costs. No host-overhead subtraction is valid: memory/cache workloads differ.

Run `python3 experiments/oversampling-efficiency-round4/agents/078/audit.py` from the repository. result.json retains raw pair scalars, source hashes, source-node/call map, command and limitations. Temporary source availability is explicit. No builds, audio, clocks, network, device actions or background jobs were launched. No fidelity or MPC qualification is inferred.
