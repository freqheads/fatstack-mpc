# Frozen 076 prospective holdout

All 30 frozen complete stereo inputs were evaluated unchanged through eight locked candidates, three native modes, four factors and four callback sizes, plus released 1x: **11,640 complete records**. Controls and exact sample-index Color events were read back by the private plugin-specific host. No fitting, normalization, trimming, tuning or CPU clocks were used.

Matched-fixed engineering screens pass **3,780/3,840**. All 60 failures are the **8 kHz Color-automation** case. `permit045`, `balanced`, `balanced_contiguous`, `post_balanced` and `post_contiguous` each fail 12 records: 2x/4x/8x at callbacks 1/37/128/511. Both post-gain candidates retain failures. Worst residual RMS is -40.45367670818568 dBFS; worst peak is -24.33937436713218 dBFS (the contiguous pair peak is -24.33937383386711 dBFS). Each default 1x and adaptive 1x route is **word-exact to released 1x in 960/960 records**.

Same-kernel screens do not establish fidelity improvement over 1x. Intentional new-filter responses versus legacy defaults are labeled separately. No qualified full-chain reference is assumed by the frozen plan; passband, phase, alias, convergence and directional fidelity acceptance remain inconclusive. No listening, MPC execution or production claim is made.

Post-capture audit rehashed every output and checked every saved event schedule and reported 32-frame delay. No output hash, trace or frozen candidate source/header/binary identity changed. The separate scalar-only callback-1 versus 37/128/511 comparison finds 0/8,640 word-exact pairs across all three modes, including defaults. This diagnoses callback-dependent words; it is not a new fidelity gate or attribution to adaptation. Primary criteria and outcomes are unchanged.

Complete arrays, traces, commands and metrics remain in `/private/tmp/fatstack-r3-097`. The separate derived-array inventory contains 11,641 arrays, including the initial successful post-GO smoke record, totaling 10,842,057,600 bytes. Nothing was deleted. Frozen inputs, sources, locks, traces, scalar metrics and failures are excluded from that cleanup inventory. CPU-plan metadata drift and restoration are preserved separately; both original locks remain unchanged. No render, build or audit jobs remain.


## Availability after verification

After capture and the final integrity audit, the root coordinator verified [lossless scalar archives](../../coordinator/results/scalar-archives.json) and removed only the 11,641 inventoried derived output arrays, totaling 10,842,057,600 logical bytes. The [cleanup receipt](../../coordinator/results/derived-audio-cleanup.json) records the exact size/hash checks and exclusions. Output paths in the capture manifest now describe historical arrays rather than current availability. Frozen inputs, candidate libraries, source, locks, scalar metrics, traces, all failures and older studies remain. The original capture results and metrics were not rewritten.
