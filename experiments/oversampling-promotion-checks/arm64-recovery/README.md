# ARM64 exit crash fixed; MPC benchmark completed

The experimental ARM shared-library link did not finalize registered C++ static
destructors on unload. A cached FIR-plan registry therefore left a destructor
scheduled for process exit after its code had been unmapped. The repaired link
runs that cleanup before unload. No DSP arithmetic, audio object, parameter,
default or installed plugin changes were needed.

The fix is verified on the actual MPC XL, and the original uninstrumented
benchmark now completes. Adaptive processing with an 8× ceiling costs
**1.58–2.03× released 1× CPU** across the tested cases. This is close to the
user's accepted approximate 2× first-pass budget; closer to 1× remains the goal.
The user subsequently explicitly accepts the measured 2.03× upper endpoint.
This measured first-pass CPU result is accepted; near-1× remains a future
optimization goal. It is not a hard worst-case deadline or a listening result.

## Cause and repair

A host-only diagnostic marks output completion, plugin close, dlclose and host
destruction. The old candidate produces all 66,163 stereo frames, word-exact to
the released 1× control, and completes every marked step. It then segfaults at
process exit. This localizes the original partial stdout; it does not reinterpret
that earlier incomplete record as a passing render.

Static inspection finds __cxa_atexit registration but no FINI_ARRAY callback in
the experimental link. A separate generic C++ probe isolates this from Fatstack:
without the repair its destructor counter remains zero after dlclose; with the
repair the counter advances correctly through four load/unload cycles and the
process exits normally. The negative probe deliberately exits before invoking
its stale callback; this is a test-only failure path, not the production fix.

An optional C resource in an actual private DSP Lab source tree supplies a weak
hidden DSO handle and a fini-array __cxa_finalize call. It is packaged, installed,
and compiled for each target, then linked into the affected library. Existing
strong CRT handles take precedence. The normal plugin and test hosts retain
ordinary close, dlclose and process exit; no leaked cache, skipped unload,
RTLD_NODELETE or forced early exit masks the bug.

Repaired actual 1× and 8× instances close/unload/exit successfully on the MPC.
Repaired 1× output remains word-exact to the release. Both ARM32 and ARM64
adaptive/fixed variants link; only ARM64 executes on this device.

## Completed hardware checks

| Check | Result |
| --- | --- |
| Complete finite target renders | 160/160 |
| Historical/prepacked output identities | 80/80 pairs word-exact |
| Current adaptive/fixed 1× against release | 32/32 word-exact |
| Adaptive 8× against same-topology fixed 8× | 16/16 unchanged engineering screens pass |
| Wraparound, partial callbacks and input preservation | 24/24 verifications pass |
| CPU matrix | 64 comparisons, 256 alternating pairs, 512 timed batches |
| Cleanup | Diagnostic, repair-validation and benchmark directories removed |

Inputs are four retained procedural profiles, rates 44.1/48 kHz, callbacks 128/511,
Auto Gain off and Mix 100%. Prescribed Fatness/Color/Gain values follow each
frozen recipe. The released baseline and both benchmark hosts remain unchanged.
All correctness checks finish before CPU timings. No render, pair or failure is
excluded; the previous failed attempts remain in their own records.

The shared suite runs 129 tests:122 pass, seven skip. The additional Linux-only
normal-CRT test skips on this macOS host; actual SDK-link negative/positive probes
and Fatstack execution on the MPC supply separate target evidence. This is not
a claim of normal-GCC/Linux or ARM32 runtime coverage.

## Whole-plugin CPU

These ranges span medians of four paired runs at both rates/callbacks and both
host timing scopes. The scopes retain their different packing/cache footprints;
no overhead is subtracted. They are ranges of case medians, not confidence
intervals or independent listening trials.

| Input | Adaptive 8× ceiling / released 1× | Adaptive 8× ceiling / current fixed 8× |
| --- | ---: | ---: |
| Quiet bass | 1.923–2.032× | 1.179–1.218× |
| Driven transients | 1.930–1.984× | 1.222–1.232× |
| Quiet to hot | 1.889–1.938× | 1.199–1.206× |
| Silence/wake | 1.579–1.623× | 0.925–0.954× |

The controller is 18–23% more expensive than the same-topology fixed 8× path on
active material here. It saves about 5–8% on silence/wake. Thus adaptation itself
is not a demonstrated general CPU improvement over fixed 8×. Detector/history/
handover cost remains the next optimization target; lower selected factors and
physical FIR duty must not be inferred from mode counters alone. The fixed
comparator is the current limiter-island graph, not released whole-core 8×.

No affinity, governor or priority change is made. Heterogeneous-core scheduling
and short batch distributions limit interpretation. This is a standalone Linux
process on actual MPC hardware, not an MPC-app audio-thread/deadline, thermal,
loaded-project or listening qualification.

## Evidence and reproducibility

- [Host-only diagnostic patch](diagnostic-host.patch),
  [build plan](DIAGNOSTIC-BUILD-PLAN.json), [target diagnostic](diagnostic-run.json).
- [Shared finalization proposal](dsp-lab-elf-finalization.patch),
  [fix build plan](FIX-BUILD-PLAN.json), [build/package/suite records](fix-build.json).
- [Target proof plan](FIX-RUN-PLAN.json), [counter and actual-plugin proof](fix-run.json).
- [Repaired payload manifest](benchmark-prepare.json),
  [prospective benchmark plan](BENCHMARK-PLAN.json),
  [all captures/checks/raw timing pairs](benchmark-result.json).
- [Independent count/hash/arithmetic audit](AUDIT.json), [audit runner](audit.py).

Recreate the private dependency from the
[round-four source reconstruction](../../oversampling-efficiency-round4/coordinator/reconstruction/README.md),
then apply the [deadline proposal](../device-benchmark/deadline-dsp-lab.patch)
and the new [ELF finalizer proposal](dsp-lab-elf-finalization.patch). Recorded
compiler commands preserve source, object, ABI and contraction policies.
A production integration still requires
published shared source and an immutable dependency pin; these private artifacts
are not represented as an upstream release.

No installed plugin replacement, app restart, merge, push or release occurred.
Wanted passband/startup behavior, state/failure recovery, shared dependency
publication and in-app functional/listening acceptance remain promotion gates.
Generated audio, dense arrays and native binaries stay outside Git.
