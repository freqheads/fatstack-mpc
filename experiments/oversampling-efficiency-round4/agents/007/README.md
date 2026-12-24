# Worker 007: constant-knee history certificates

Implemented a fixed-capacity constant-run tracker in an actual private DSP Lab
source tree. It records the beginning of each equal-value run when history is
appended, then certifies an inclusive history range from two tagged endpoints.
Stale, future, over-capacity and nonpositive/nonfinite requests fail closed.
This changes execution from a repeated range scan to incremental metadata writes
and endpoint checks. No audio interpolation expression is changed.

Both contraction-off and compiler-default native builds completed 640,000 range
decisions with zero classification mismatches, zero stale acceptances and zero
word differences in 8,960,000 evaluated first-pair phase expressions each. The
probe includes constant periods, ramps, alternation, knee changes, NaN/Inf,
signed zeros, subnormals, 11 resets and repeated 128-entry ring wraps. Queries
have 2/3/38/65 inclusive entries, matching the existing count-plus-one scan.
Reference scans read 8,450,721 values; endpoint checks have an upper bound of
1,280,000 reads. Metadata writes/storage are added: these counters are not CPU
measurements or a claim of net savings.

This is a standalone implementation, not an integrated wrapper. The adapter
must seed default startup history, append committed knees once and preserve
warm/replay chronology. Full-consumer stereo/audio equivalence, all-factor
latency, wheel-only inclusion and CPU qualification remain pending. The phase
checks exercise the first interpolation pair for each range and factor; they do
not claim complete rendered output. Existing 8 kHz Color, 44.1 kHz startup and
physical passband failures remain open. No production code, pins or device was
changed; no clocks were used and no jobs remain.

Run from the repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/007/run.py
```

`dsp-lab.patch` reconstructs the header and contract in a private DSP Lab tree.
`LOCK.json` freezes sources before probe execution; commands, scalar outputs and
binary hashes are in `result.json`. Temporary source tree:
`/private/tmp/fatstack-r4-007/dsp-lab`.
