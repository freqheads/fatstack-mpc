# Eligibility-first controller evaluation

The completed research and ARM64 recovery were merged and pushed to main at
758a8532a9e72d6bd3f94e09c012d2375d40773c before this study began. This new
isolated branch tests one small exact optimization: evaluate the existing
finite/activity eligibility predicate before the pure FIR transparency model.
Both detector histories still update on every frame. Budgets, safety policy,
hold/replay/fade, controls, state and reported 32-frame delay are unchanged.

The candidate preserves all 384 native audio/routing comparisons exactly and
all 256 target renders word for word. Actual MPC CPU savings are modest:
about 0.2–0.6% on driven transients,0.8–1.3% on quiet-to-hot and 0.5–0.8% on
silence/wake. Quiet bass is effectively unchanged, including small regressions.
This does not solve the controller's previously measured 18–23% active-material
overhead or establish a near-1× solution.

## Why this test is distinct

The old code computes the LTI model even when an existing finite/activity
condition already makes a native downshift ineligible. The new code puts that
pure predicate behind the existing condition. All extrema/variation updates
and subsequent decisions remain in the same chronology. It does not repeat the
previous failed naive dirty-queue rebuilding approach, pool future observations,
change the numerical floor or widen any acceptance gate.

This is Fatstack-specific controller composition. No reusable mechanism, DSP
kernel, SDK or shared checkout is changed. Existing DSP Lab capture/provenance,
workspace and paired-timing APIs are reused; target links retain the qualified
shared ELF finalization support from the accepted parent.

## Preservation checks

| Check | Result |
| --- | --- |
| Extended counter-host qualification against original host |8/8 complete outputs and original trace fields exact |
| Native candidate/parent audio and seven routing counters |384/384 exact |
| Actual MPC candidate/parent and both host scopes |256/256 complete finite renders;64 exact four-render groups |
| Actual MPC wrap, partial-callback and input checks |16/16 pass |
| ARM target builds |ARM32/ARM64 compile/link; only ARM64 executes |

The native matrix uses the three retained 16397-frame stress profiles, rates
8/44.1/48/96 kHz, callbacks 1/37/128/511 and ceilings 1/2/4/8 under both wrapper
compiler policies. Existing vendor objects are reused; this is not whole-stack
SDK-default qualification. The target matrix uses the original four benchmark
profiles at 44.1/48 kHz and callbacks 128/511, all four ceilings and both scopes.
Exactness includes original startup, exact Color events where prescribed and
tails. There is no fitted alignment, normalization, gain or trimming. These are
retained cases, not new blind inputs or listening tests.

## Measured whole-plugin CPU

The 48 kHz pilot retains 32 comparisons,128 alternating pairs and 256 timed batches.
Each comparison has four AB/BA pairs. Ranges below span paired medians over
128/511 callbacks and the historical/prepacked host scopes. Every sample stays;
there is no overhead subtraction or convenient outlier exclusion.

| Input | CPU saving versus accepted adaptive parent | New candidate / actual released 1× |
| --- | ---: | ---: |
| Quiet bass |−0.23% to +0.01% |1.938–2.040× |
| Driven transients |0.23–0.62% |1.937–1.979× |
| Quiet to hot |0.84–1.28% |1.874–1.914× |
| Silence/wake |0.49–0.77% |1.578–1.610× |

These small descriptive differences are not statistical significance claims.
The results do not justify saying the controller is broadly much faster. The
44.1 kHz CPU pilot is not repeated here; only its exact audio preservation is
checked on hardware. Heterogeneous scheduling is uncontrolled and no affinity,
governor or priority change occurs. This is a standalone process, not MPC-app
callback deadlines, loaded-project testing or listening acceptance.

## Outcome and next work

Keep this as a small exact controller simplification and a measured incremental
candidate. Profile the remaining history/variation work before a larger change;
its component cost has not been isolated by this pilot. Any deferred-update
proposal must account for bounded callback cost and exact causal recovery, and
must not silently repeat the earlier 7.12× queue-work failure. Preserve the
accepted approximately 2× first-pass result while aiming closer to 1×.

The [plan](PLAN.json), [source patch](eligibility-first.patch),
[native validation plan/results](validation.json), [target builds](target-build.json),
[prospective device plan](DEVICE-PLAN.json), [all hardware records](device.json)
and [independent audit](AUDIT.json) retain sources, binary/input hashes, actual
counters, controls/calendar and raw pairs. The audit independently recounts all
checks and recomputes every stored ratio with zero discrepancy. Reproduction
uses a fresh stage and recorded compiler recipe; old plans/results must not be
overwritten. Local source stages/objects/payloads are not bundled binaries.

Main's just-pushed commit has passing audio hygiene and actual Ubuntu/macOS
runtime-reuse jobs under both compiler policies. That CI validates the maintained
consumer; it does not compile this isolated experimental candidate. See
[audio hygiene](https://github.com/freqheads/fatstack-mpc/actions/runs/51660723189)
and [runtime parity](https://github.com/freqheads/fatstack-mpc/actions/runs/51660723152).

All temporary device files are verified removed. No installed plugin, app,
production source/default/pin or release changes. The new work remains on
codex/oversampling-controller-overhead; the merge/push at the beginning applies
to the completed parent. Earlier response/state/dependency/in-app acceptance
gates remain open. No generated audio, dense arrays or native binaries in Git.
