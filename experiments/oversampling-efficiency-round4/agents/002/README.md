# Worker002: deferred unsafe witness

A current sample that already fails the conservative peak/knee inequality proves that the 81-frame window cannot permit the native route. The private DSP Lab proposal records the peak/knee pair in an independent ring while deferring extrema queue updates. The next undecidable sample reconstructs the preceding80 pairs before the current push.

Both contraction-off and compiler-default native probes produced zero decision mismatches over216,000 frames each. The12 scenarios include quiet startup, driven stereo, one-sided hot channels, knee automation, nonpositive knees, signed zeros, NaN in either channel or the knee, infinity, and knees above1. The original sequential windows remain the oracle, with the original comparison grouping. Nonfinite input suppresses elision until81 consecutive finite observations have arrived.

This is a bounded mechanism demonstration, **not an integrated candidate or CPU improvement**. It elides112,682 observations but reconstructs17,939 times, resulting in1,538,438 queue-pair pushes versus216,000 baseline pushes: roughly7.12times as many. An alternating hot/quiet witness makes naive deferred reconstruction unattractive. A sustained-hot-only scheduling policy or last-unsafe timestamp certificate needs separate validation.

The plugin's `observeFrame` pre-observes up to64 samples before `renderSpan` advances its history cursor. A shortcut that marks existing plugin queues dirty and rebuilds from that history loses pre-observed samples. The proposal's own ring avoids that specific mistake. Its source is not inserted into the plugin, so whole-consumer parity, callbacks, automation/reset/tails, stereo routing and CPU remain unestablished. Existing8kColor,44.1kstartup and passband failures remain open. No production source or binary was changed.

The first compile attempts could not find the C++ standard headers. The retained runner explicitly supplies the installed macOS SDK libc++ include path; both corrected recipes succeed. No performance clocks were run.

Run `sh experiments/oversampling-efficiency-round4/agents/002/run.sh` from the repository root. This writes binaries only into the owned temporary directory. Exact commands, hashes and outputs are in `result.json`; `proposal.patch` adds the shared header to a private DSP Lab tree.
