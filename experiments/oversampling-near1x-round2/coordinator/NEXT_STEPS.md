# What the next implementation should solve

The target is better fidelity than released 1× with total plugin CPU close to
1×. A fast implementation of the existing 8× response does not establish that
target: the current filters themselves introduce passband and phase error.

1. Retain the measured CMSIS Float32 and exact control-work reductions as
   implementation candidates. Compare complete graphs; do not add isolated
   kernel speedups together.
2. Design a declared filter target around the independently qualified longer
   reference. Measure passband, phase, aliasing and transient error separately,
   then compare complete plugin records against 1×. The long reference has
   128-frame offline latency; it cannot silently replace the 32-frame product.
3. Preserve the selected 2×/4×/8× ceiling with adaptive processing by default,
   without a separate toggle. Keep old projects on their fixed full-core graph.
   Validate 1× reductions and ceiling-decrease handovers separately.
4. Consolidate compatible reusable proposals into DSP Lab, resolve patch/API
   conflicts, finish package and complete-consumer tests, and publish an
   immutable dependency before production integration. Private proposal headers
   are research artifacts, not a maintained installed backend.
5. Benchmark the exact composed candidate against released 1× and each fixed
   factor, including detection, history, transitions and output processing.
   Retain all four original asymmetric inputs and the explicit mono case.
6. Qualify actual MPC execution and controlled listening before changing product
   defaults. Native compilation and Mac timings do not establish either.

Do not retry the unchanged plain residual graph, short/halfband filters,
minimum-phase/IIR alternatives, split-band omission or pruning rules rejected
in this round. A revised proposal needs a changed mechanism and a declared
objective, with the old failing witness retained as a regression case.
