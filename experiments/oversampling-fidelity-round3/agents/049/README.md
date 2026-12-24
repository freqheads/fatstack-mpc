# Executed work attribution

All ten complete records are byte-identical between the instrumented artifact
and its own unmodified parent. This is instrumentation preservation; sparse044
and guardband still differ as previously recorded. Outputs are retained in the
private temporary directory with hashes in result.json. No clocks were read.

The first callback is the cold segment; all remaining callbacks are the warm
segment, including automation, route changes, replay, and original tails.
Setup/reset/configuration before processing is excluded. Runtime path resets
and priming are counted when they occur, rather than extrapolated statically.

The busy warm sparse run executes 140,898 G65 scalar dots, 1,528 direct257 dots,
1,203,214,848 bytes of explicit scalar history shifting, 73,885 nonzero events,
and 2,373,547 event coefficient MACs. It also copies 4,560,896 bytes into the
unclipped512-float array. U processes the same block shapes as guardband:
2,223 calls of64 base frames, two of32 and two of45. Its eight phase kernels
therefore also receive block inputs. There is no evidence here for the proposed
one-frame CMSIS U cause. The corresponding guardband D calls receive512 high
rate samples (plus partial blocks);044 replaces those with per-base-frame sparse
composition work. This is a concrete execution difference for subsequent block
execution experiments, not a measured allocation of CPU cost.

The report retains counters for every original workload plus mono; zero fields
are absent in the text receipts and JSON summaries. Mono shares only while the
actual float input/history eligibility holds. It must not be assumed from the
fixture name. Runtime resets/replay are visible in the mono trace.

Private counter contract: runtime_operation_counters.hpp is experiment-only,
single-thread observation storage in a private staged DSP Lab tree. Existing
DSP Lab provenance helpers write the report; no generic production framework
is proposed. Integer increments never feed audio/state calculations. Counters
count executed source operations; overflow is outside these bounded records.
The caller clears after preparation, dumps after the first callback, clears,
and dumps after the remaining record. No allocations occur in counter updates.
It has no audio latency, control policy, or arithmetic changes. The retained
patch and run.py reconstruct both private stages. This instrument is unsuitable
for timing, concurrent plugin instances, or general use without API redesign.

CMSIS input/history byte counters are logical source-copy models at validated
wrapper invocations. In particular history copy bytes use numTaps minus1 per
executed call; vendor object instructions and traffic were not instrumented.
Upstream core/detector work and all ordinary output-copy boundaries remain
executed and included in audio comparisons, but are not exhaustively counted.
No CPU, ISA, hardware, listening, or production readiness claim follows.
