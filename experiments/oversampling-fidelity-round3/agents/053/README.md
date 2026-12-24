# Hard ceiling decrease: independent warmed target

The actual BALANCED island matches the independently continuously warmed target
exactly across all 512 samples after each tested ceiling decrease. All 24 complete
4,096-frame stereo records also match the prospectively declared stitched reference
(old path before the event, lower target from the event). There are no above-cap
route violations. This is a bounded numerical witness, not universal handover proof.

Tested decreases are 8× to 4×, 8× to 2×, and 4× to 2×, each at frames 1537 and
2048 with callback begin events at 1, 37, 128, and 511 frames. Inputs contain
asymmetric, hot arithmetic sequences, event-adjacent impulses, stepped knees and
gains, initial silence, and final silence/tails. The continuously warmed reference
has independent Path objects and history. No output is aligned, trimmed, scaled,
or normalized. The strict gate is exact equality, prospectively recorded in
plan.json. Complete raw six-column Float32 records (input L/R, actual L/R,
reference L/R) remain in /private/tmp/fatstack-r3-053 with hashes in result.json.

BALANCED's ceiling change immediately warms and selects the lower path. It sets
remaining to zero; there is no 512-frame old-path fade after a ceiling decrease.
The test nevertheless includes every sample of that full window. The private
visibility patch only exposes island internals to the test. Shared kernels,
policies, source arithmetic, dependency pins and production files are unchanged.

This executes the actual SDK-included island/Path implementation, rather than the
entire wrapper. Scalar capture is used while callback begin events vary; bulk
capture equivalence is not established here. The model declares 32-frame base
alignment. Actual frequency-dependent phase/group delay was not measured and
must not be inferred from the declared delay or exact same-topology comparison.
There is no new quality-over-1×, CPU, listening or MPC hardware claim.

Run with:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/053/run.py
```
