# Actual MPC CPU with a 4× adaptive ceiling

The 4× ceiling costs **1.42–1.73× released-1× CPU** on the tested MPC XL,
meaning about **42–73% extra CPU**. It is measurably cheaper than the 8× ceiling:
about 12–14% less total CPU on driven/quiet-to-hot inputs,26–29% less on quiet
bass and 6% less on silence/wake. It is not a near-1× solution.

This uses the unchanged eligibility-first experimental candidate, not the
released plugin's existing oversampling implementation. No audio code, UI,
parameter mapping, dependency pin or installed plugin changes in this study.

## Direct paired measurements

| Input | Adaptive 4× / released 1× | Extra CPU over 1× | CPU saved versus adaptive 8× |
| --- | ---: | ---: | ---: |
| Quiet bass |1.423–1.441× |42.3–44.1% |26.0–29.2% |
| Driven transients |1.691–1.728× |69.1–72.8% |12.3–12.8% |
| Quiet to hot |1.618–1.652× |61.8–65.2% |13.0–13.8% |
| Silence/wake |1.479–1.514× |47.9–51.4% |5.5–6.2% |

Each comparison directly pairs adaptive 4× with the named reference under the
same inputs/controls. The 8× savings are measured against the same current
candidate at an 8× ceiling, not inferred by dividing unrelated past medians.
The range spans four-pair medians at 44.1/48 kHz,128/511 callbacks and both original
historical-host and prepacked-process scopes. They are not confidence intervals
or worst-case deadlines. All raw AB/BA members remain; no overhead is subtracted
and no sample is excluded. The two scopes keep their different packing/cache
footprints. CPU affinity, governor and process priority remain unchanged.

A third direct comparator measures the current fixed 4× limiter-island graph.
Adaptive 4× is about 5% more expensive than fixed 4× on quiet bass,28% on driven
transients,24–25% on quiet-to-hot and 7–9% on silence/wake. This is controller/
history/handover cost in the total plugin, not an isolated detector benchmark.
The fixed 4× graph is not the released whole-core 4× implementation.

## What this means for the control

The user proposes an Off/On control if 4× offers little CPU benefit over 8×.
The data shows a real benefit from retaining 4× capability, particularly on bass.
On active transient material the saving is smaller, but still about 12–14% of
total plugin CPU. Factor reduction does not reduce the host-rate tonal/dynamics
core and detector work proportionally; only part of the graph runs faster.

I would retain the 4× ceiling choice for now. An Off/On interface could still be
useful later if the internal controller selects 4× or 8× under validated fidelity
and state-handover gates. The current prototype switches between native and its
selected ceiling; it does not yet have a validated intermediate-factor selector.
The user's already accepted approximate 2× first-pass budget also makes an 8×
ceiling a plausible future On policy, but that prioritizes quality/simplicity
over the measured CPU saving available at 4×. No UI decision is silently made
from these measurements.

The user subsequently explicitly waives compatibility with old oversampling
factor settings for this specific change. A later control redesign can therefore
change that mapping without preserving old factor selections or adding migration
machinery. This waiver concerns the oversampling setting; state/input safety
and the remaining fidelity checks still apply. This study implements no boolean
control and establishes no listening equivalence between 4× and 8×.

## Correctness before clocks

| Check | Result |
| --- | --- |
| Complete finite target renders |160/160 |
| Historical/prepacked host output identities |80/80 exact pairs |
| Candidate 1× / released 1× anchors |16/16 word-exact |
| Adaptive 4× / matching fixed 4× |16/16 original engineering screens pass |
| Wrapped schedules, partial blocks and input preservation |32/32 pass |
| CPU matrix |96 comparisons,384 alternating pairs,768 timed batches |
| Cleanup |Owned temporary device directory removed |

The separate 4×/8× waveform diagnostic passes the old matching screen in 8/16
cases. That is a comparison between different ceilings, not a pass/fail gate
for this CPU study or a hearing threshold. All 16 measurements remain, including
failures. Do not infer that 4× universally sounds the same as 8×. The matched
fixed 4× checks are a separate preservation claim.

Tests run as standalone aarch 64 Linux processes on the MPC XL, app 3.11.0.12,
using four retained procedural profiles, the exact previously verified binaries,
Auto Gain off, Mix 100% and each recipe's frozen Fatness/Color/Gain values. Both
hosts and the qualified deadline helper remain unchanged. Every payload hash
is verified before loading. All required cold qualification precedes timings.
The run completes in about 410 seconds; no app restart or plugin install occurs.

These data do not establish MPC-app audio-thread deadlines, long thermal/load
behavior, all controls/program material, ARM32 runtime or listening acceptance.
The published plugin continues to use its existing graph; this is the adaptive
research candidate only.

## Evidence

- [Prospective plan and full payload manifest](PLAN.json).
- [Thin Fatstack matrix runner](device.py), using existing SDK transport and DSP Lab APIs.
- [All captures, checks and raw timing pairs](device.json).
- [Independent audit](AUDIT.json) and [audit runner](audit.py).

The audit verifies tuple coverage, full finite output lengths, source-candidate
identity, all required checks, alternating pair order, policy/library bindings,
iterations/warmups, every ratio and verified cleanup. CPU-median recalculation
has zero discrepancy. It is a post-run audit, not a retrospective source freeze.
No generated audio, dense arrays or native binaries are committed.
