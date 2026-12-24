# Worker 084: selected 4× reachability

The corrected CMSIS controller has no intermediate 2× decision at a fixed
selected 4× ceiling. Source requests only `ceiling` or `ceiling+3`: route 2 is
FIR 4× and route 5 is the native alias. Reset, safety upshift, sample-rate change
and ordinary transition assignments preserve that set for valid fixed ceiling.

The actual compiled island probe processed 13,200 frames at 48 kHz using
one-frame callbacks: route 2 appeared 12,179 times, route 5 appeared 1,021 times,
route 1 (FIR 2×) never appeared, and ceiling violations were zero. A 512-frame
fade can execute the previous path as well as the reported target route.
Built-in counters report `[0,0,13200,0,2,64,1]`; native and FIR frames share bin 2,
so those counters alone cannot establish execution-factor occupancy.

`state-graph.json` retains source anchors and guard-erased closure. A synthetic
5→1 edge is detected and rejected by the exclusivity assertion. This illegal
edge means illegal to the established two-route controller graph, although 2×
is numerically below the 4× ceiling: ceiling-bound testing alone cannot detect it.
The reusable closure helper and explicit API contract live only in the private
DSP Lab copy; `dsp-lab-extension.patch` reproduces that optional extension.

See `result.json` for commands, hashes, compile failure/recovery and limitations;
`source-lock.json` and `PLAN.json` were written before execution. This does not
support an optimal multifactor selector, whole-plugin fidelity, CPU savings or
hardware claims. Production and shared sources are untouched. No jobs remain.
