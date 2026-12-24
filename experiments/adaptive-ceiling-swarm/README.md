# Adaptive oversampling: 100-agent study

The study found a useful optimization for linear passages, but **did not
establish consistently higher fidelity at total CPU close to 1×**. On the
measured Mac, cheaper candidates use about 1.25–1.28× released 1× CPU on quiet
bass, versus 1.62× for the previous Auto prototype. Driven signals still cost
about 3.3–3.5×. No production default, release or device installation changed.

The objective remains better fidelity/character than 1× with total plugin CPU
as close to 1× as practical. Selected 2×/4×/8× should become adaptive ceilings,
without an extra Adaptive toggle; existing projects must retain their original
fixed-factor sound. No numeric CPU cutoff or hearing threshold was approved.

## CPU results

These are medians of four alternating whole-callback process-CPU pairs,
normalized to **released 1×**, at 48 kHz with 128-frame callbacks on native
Apple ARM64 macOS. Auto Gain is off, Mix is 100%, and Output trim is 0 dB.
Detector, history, replay and transitions count; setup is outside the clock.
A value of 1.00 means the same CPU cost as that baseline.

| Private candidate | Quiet bass | Busy transients | Quiet → hot | Silence/wake |
| --- | ---: | ---: | ---: | ---: |
| Previous Auto | 1.619× | 3.351× | 3.438× | 2.664× |
| Fused 65-tap FIR | 1.275× | 3.340× | 3.422× | 2.366× |
| Symmetric double FIR | 1.262× | 3.365× | 3.426× | 2.373× |
| Pruned 57-tap FIR | 1.259× | 3.379× | 3.375× | 2.353× |
| Symmetric Float32 FIR | 1.254× | 3.330× | 3.479× | 2.374× |
| Fused FIR + cached detector | 1.266× | 3.337× | 3.432× | 2.339× |

The fused route replaces upsampling/identity-clipping/downsampling with one
equivalent base-rate filter only when the actual limiter-input certificate
establishes linear operation. It preserves the selected filter response and
32-frame delay. It helps quiet passages; sustained nonlinear operation still
needs the expensive path. Symmetry, pruning, precision and detector caching
provide small or workload-dependent differences here, with distinct numerical
tradeoffs. This is not evidence that the most complicated variant is preferable.

The complete run contains **240 comparisons / 960 alternating pairs**, including
511-frame callbacks and direct fixed 1×/2×/4×/8× references. Experimental 1×
already includes history bookkeeping, so its ratios are reported separately
from released 1×. [All tables](coordinator/CPU.md) ·
[raw pairs and commands](coordinator/results/candidate-cpu.json).
No builds or other campaign renders overlapped the measured phase; machine-wide
exclusivity was not established. These are not MPC CPU-meter percentages.

## What the quality tests establish

All **48 matching-input records** (six candidates × four synthetic workloads ×
two callback sizes) pass the unchanged engineering screens against same-topology
fixed 8×. These reuse the eight timing input/block combinations; they are not
48 independent listening examples. Full original stereo output includes
startup, silence, attacks and tails, with no fitted gain/delay or normalization.

The 64×/128× convergence screen passes on those same eight combinations. On the
driven transient and quiet-to-hot inputs, the fused/cache candidate reduces RMS
residual against that 128× reference by about 46.3 dB and 54.0 dB relative to 1×.
Large reductions on quiet bass mostly reflect matching the reference's linear
filtering; they should not be advertised as audible quality improvement.
[Matching-input scores and reference convergence](coordinator/results/candidate-quality.json).

There are important limits:

- The prototype oversamples the final clipper. Its filters, compressor and
  control clocks remain at the host rate. Compressor-generated aliases remain.
- High-factor references share finite-FIR filtering and compressor behavior.
  Shared errors can cancel. A separate demanding burst fails 64×/128× convergence
  and remains a failure; these eight passes do not supersede it.
- The current resampling filter attenuates near-Nyquist content. Matched delay
  does not make raw 1× transparent: an 8×→1× test changes the settled 22.5 kHz wet
  level by 16.6 dB. The cheap linear route retains the filter for this reason.
- The RMS/peak/10 ms/SNR screens are engineering diagnostics, not hearing
  thresholds. No authorized representative program-material cohort or completed
  controlled listening trial establishes preserved character or inaudibility.

See workers [001–013](WORKERS.md), [077](agents/077/result.json),
[092](agents/092/result.json), [093](agents/093/result.json) and
[096](agents/096/result.json) for the evidence and reference limits.

## Ceiling, state and lifecycle evidence

Separate private controller/state prototypes demonstrate the intended interface
without adding a parameter: fresh instances can adapt beneath the selected
ceiling, and old chunks select the legacy fixed-factor graph. Instrumentation
counts every path render, including replay and old fade branches, rather than
relying on incomplete selected-mode counters. Tested reductions/promotions
stay within their selected ceiling. Explicit 1× performs no detector scan or
FIR render and matches released audio in its cohort; history writes remain.

The current conservative adaptive-2× prototype always runs 2×. It preserves that
factor but has no adaptive CPU saving. The cheap fused candidates above are
**8×-ceiling studies**; they have not been combined with the full 2×/4×/8× state
prototype into one qualified production implementation. Choosing 4× cannot
promise the output of fixed 8×.

Legacy graph dispatch is essential: all 24 tested oversampled comparisons
between released full-core processing and the limiter-only graph fail the
waveform gates. They cannot be treated as a transparent upgrade. Actual SDK
legacy chunk/automation tests preserve audio, but state acceptance has limits:
UI popup values reset on load, complete chunk bytes need not match after reset,
and resaving through an older release strips the new marker. Factory programs
currently retain their instance's graph lineage; that policy needs product
confirmation. See [050–059](WORKERS.md) and [079](agents/079/result.json).

Finite tests also cover exact 64-frame replay, history wrap, rate changes,
capacity growth, interleaved instances, automation, silence/wake and stereo
cancellation. A 63-frame replay fails tiny impulse witnesses; it is not exact.
Capacity-growth comparisons use the same algorithm with buffers preallocated,
not an independent fidelity oracle. Default compiled-out builds pass 128 cases /
4,194,304 exact Float words in [099](agents/099/result.json).

## Callback tails and memory

A separate instrumented run uses the same warmed cyclic schedule for timing
and output validation: three complete clips plus 64 callbacks, then 1,500
callbacks per library. Both adaptive outputs pass against fixed 8× over the
entire measured window, including six replay callbacks each. Warmup outputs
are not captured; complete cold-start records remain the primary quality panel.

| Instrumented native path | Median wall time | p99 | Observed maximum |
| --- | ---: | ---: | ---: |
| Previous Auto | 24.40 µs | 57.17 µs | 136.50 µs |
| Fused FIR + cache | 19.42 µs | 57.54 µs | 76.00 µs |
| Fixed 8× | 48.42 µs | 56.67 µs | 71.17 µs |
| Fixed 1× | 15.25 µs | 17.75 µs | 33.67 µs |

Clocks/fences are included; trace/output copying occurs between callbacks.
This is one serial pass per library, not paired speed evidence or a worst-case
MPC deadline guarantee. Raw callback observations remain local and hashed;
[quantiles, worst events and warm-output scores](coordinator/results/callback-tails.json)
are retained without audio or long sample arrays.

The scalar dual-graph prototype requests 651,568 heap bytes at a minimum
512-frame capacity, and 1,655,088 after growth to 4,096. At 512 frames it uses
144,224 bytes (about 141 KiB) more than the scalar legacy source baseline.
These are requested C++ heap bytes, not total DRAM or image-cache memory;
allocator metadata, direct C allocations, stack and globals are excluded.
[Original measurement](agents/085/result.json) ·
[shared-ledger replay and baseline comparison](coordinator/results/allocation-replay.json).

The generic allocation ledger now lives in a private DSP Lab proposal with
contracts/API documentation, and reproduces every original worker-085 scalar
exactly. The original harness is a frozen historical snapshot; use
[the shared-ledger recipe](coordinator/allocation_replay.py) for maintained
reproduction. New shared APIs still need full suite/package integration and a
published pin before consumer promotion. Other generic FIR/extrema proposals
are also retained as DSP Lab patches, without changing the consumer pin or SDK.

## Rejected shortcuts and promotion decision

Sparse current-input scans, peak-only bounds, RMS/crest and local-slew shortcuts
miss unsafe cases. A conservative cached history retains some old peaks and
changes routing; it is not exact controller equivalence. Half-band cascades fail
the selected response, and antiderivative candidates change delay/passband or
fail the intended nonlinear correction. These failures and negative controls
remain in [the worker results](WORKERS.md); they are not retuned away.

**No candidate is promoted.** The next decision needs one integrated
ceiling/state/cheap-path implementation, a better-qualified fidelity reference
including passband/alias limitations, and direct total-cost measurements on the
actual MPC. Authorized real material and controlled listening are also needed
for character/inaudibility acceptance. This study does not authorize device
uploads, installation or app restart. Hardware testing needs an exact candidate
and fresh device permission.

## Accounting and reproduction

[All 100 work packages](WORKERS.md) have returned: experiments, replications and
independent audits, including measurement preparation and rejected ideas. They
are not 100 novel algorithms, statistically independent votes or listening
trials. Four available slots required bounded batches. The
[sub-swarm log](agents/100/launches.json) verifies 80 unique actual children;
19 earlier workers and worker 100 complete the count, excluding the root agent.
The first 19 canonical launch names were not retained in campaign files; that
provenance limit is explicit in [the accounting manifest](accounting.json).

The frozen production baseline is `320cdb65a97a6f6851799b24c7d37581577023d2`.
Workers use private source stages and the pinned DSP Lab for shared primitives,
metrics, timing, provenance and disposable audio. Scalar reports, reconstructing
patches and recipes are retained under `agents/`; generated audio/binaries stay
outside Git. Source/artifact pins and checked hashes are retained, but complete
transitive SDK/header/compiler provenance is not independently established;
see [091](agents/091/result.json).

Install `requirements-dsp-lab.txt` into the experiment interpreter. Worker
recipes record their commands/dependencies; temporary paths and hashes alone
do not establish artifact availability. Reconstruct required private stages
from their owning recipes. [The main comparison recipe](coordinator/compare_candidates.py)
requires a fresh output directory and writes incomplete/failure records on
errors. `--quality-only` invokes no clocks. Timings require
`--quiet-window-confirmed` after campaign builds/renders stop.
[The actual failure/stale-output negative control](coordinator/results/adapter-negative-control.json)
verifies those reporting guards. [Worker 100's acceptance audit](agents/100/result.json)
keeps unresolved CPU, hardware and listening gates separate from numerical passes.
