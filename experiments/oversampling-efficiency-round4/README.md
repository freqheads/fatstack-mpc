# Fourth oversampling efficiency study

The goal of better fidelity with CPU close to released 1× is **not met**. The new guard fixes a demonstrated tail mismatch against the selected fixed-factor path, but both finalists cost substantially more than 1×. Neither is promoted to production. The previous round was merged and pushed to main at `180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9` before this isolated study began.

The completed campaign used 99 distinct workers and one coordinator, with two workers running at once under the four-slot limit. These are 100 agents, not 100 successful algorithms or independent listening trials. Assignments include implementations, falsifications, input verification and audits; the [worker table](agents/100/WORKERS.md) and coordinator records retain actual outcomes and limitations.

## What changed

A retained 8 kHz Color regression matched during active processing, then diverged when adaptation returned to native processing in the tail. The pre-limiter signal, knee, gain and activity histories were identical across routes. The tail contained a strong near-Nyquist component below the limiter knee: native output RMS was about 0.0573, while fixed 8× produced about 0.0121. Limiter linearity alone did not make the resampling filters transparent.

The new experimental guard accounts for the complete linear FIR operator, using DC, slope and curvature bounds plus a Float rounding allowance. Its decisions are causal. The two finalists share the same kernels, filter coefficients, controls and 32-frame reported delay. They differ in downshift eligibility: the original 250 ms hold, or 81 consecutive eligible observations derived from the existing history support. A declared numerical reference floor avoids treating negligible startup noise as a reason to run the high-rate path. These are engineering policy choices, not hearing thresholds or a formal whole-pipeline proof.

Both include earlier controller, output-copy and compatible FIR-history improvements. Reusable code in the integrated candidates lives in actual private DSP Lab source trees, with contracts, examples and package checks. Production DSP, UI, defaults, dependency pins, SDK and shared DSP Lab checkout remain unchanged.

## Measurements

The fresh protocol locked candidate, control, host and input identities before outputs. Its 1,200 successful captures comprise 1,152 primary records and 48 explicitly declared released-1× anchors. For **each** finalist:

| Check | Result |
| --- | --- |
| Fresh complete-record fixed-factor engineering screen | 384/384 pass |
| Fresh records exactly matching the fixed control | 96/384, all selected 1× |
| Selected 1× comparisons exactly matching the release | 96/96 |
| Retained 8 kHz tail regression | 32/32 screens; all 32 postfade tail windows exact |
| Live-control prefix regressions | 128/128 exact prefixes |

The 48 release anchors are reused across policies; some normalized 48/96 kHz inputs share bytes. These counts overlap other regressions and are not a sonic similarity percentage. Full-record scores use no fitted gain, alignment, normalization or trimming. The existing screen is an engineering criterion, not approval of inaudibility.

The final serial CPU matrix retains **600 comparisons and 2,400 alternating pairs**, including a separately frozen 40-comparison supplement for direct adaptive-8× versus current fixed-1× cost. It compares actual released 1×, matching current fixed factors, and the older adaptive prototype. The fixed references use the current limiter-only topology, not the released full-core 2×/4×/8× paths.

The following ranges span the paired medians at 128/511-frame callbacks. Each case uses four alternating pairs. A ratio of 1.00 is actual released 1× CPU; these are native Mac measurements.

| Input | Long hold, 8× ceiling | Support hold, 8× ceiling |
| --- | ---: | ---: |
| Quiet bass | 1.81–1.85× | 1.78–1.84× |
| Driven transients | 2.04–2.05× | 1.97–2.00× |
| Quiet to hot | 2.02–2.03× | 1.98–2.01× |
| Silence and wake | 1.62–1.62× | 1.56–1.56× |
| Mono driven | 1.63–1.81× | 1.68–1.97× |

The narrower prepacked-call measurements agree on the main limitation: support-hold driven 8× costs 1.97–1.99× released 1×; quiet bass costs 1.78–1.88×. They are a separate clock boundary with different input/cache context, not an overhead subtraction.

The shorter eligibility policy gives modest or mixed improvements. It does not recover near-1× cost. The quiet-bass 8× result also regresses substantially from the earlier unsafe prototype. Faster results cannot justify retaining its demonstrated tail error.

Package validation includes all 30 generic headers, contracts and examples in the private wheel/source distribution, eight wrapper rebuilds using installed wheel headers alone, and 320/320 exact source-versus-wheel recordings. The shared suite ran 122 tests: 116 passed and six were skipped. Functional cohorts cover two wrapper arithmetic policies; the existing vendor objects were reused, so this is not whole-stack SDK-default qualification.

## Rejected shortcuts to retain

| Idea | What the evidence showed |
| --- | --- |
| [Shorter FIR replay](agents/020/README.md) | The current 64-frame replay is needed; 63 frames changes earliest-support outputs. |
| [Immediate dirty-queue rebuilding](agents/002/README.md) | The naïve scheme performs 7.12× the baseline queue work. This is an operation count, not a measured CPU ratio; its package closure is incomplete. |
| [Curvature-only intermediate selection](agents/027/README.md) | A zero quadrature error budget can coexist with different actual FIR outputs. Filter-operator/state/rounding differences cannot be omitted. |
| [Antiphase sharing](agents/040/README.md) | Signed-zero and nonfinite behavior break the required exact symmetry. |
| [Native-result caching](coordinator/results/interim-summary.json) | Exact regression output did not produce a consistent CPU benefit. |

New source layouts and smaller copy counts remain hypotheses until complete-plugin timings show a benefit. The worker table retains additional failed controls, domain restrictions and source-provenance exceptions.

## Remaining limits

The higher-rate full-chain reference remains unqualified: the retimed 8×/16× experiment fails complete-record convergence. The independent long-FIR reference retains nine failures out of fifteen comparisons. The new results establish consistency with the selected fixed path, not general fidelity improvement over 1× or inaudibility.

The 44.1 kHz filter passband loss and inherited startup callback dependence remain. A physical-frequency redesign improved one edge but failed the existing response gates. Actual MPC CPU, target arithmetic and listening acceptance were not measured. The selector still chooses native processing or the selected ceiling; a validated intermediate 2×/4×/8× optimizer is absent.

Malformed-state semantics, failed-configuration behavior and generic tap/stride bounds also retain documented limits. No device installation or release was performed.

## Evidence

- [Repository/evidence checks](coordinator/FINAL_CHECKS.md).
- [Final summary and raw CPU cases](coordinator/results/final-summary.json), [fresh results](coordinator/results/fresh-holdout.json), [source lock](coordinator/final-source-lock.json) and [evaluation plan](coordinator/final-evaluation-plan.json).
- [CPU protocol](coordinator/final-cpu-plan.json), [fixed-1× supplement](coordinator/final-cpu-fixed1x-plan.json) and [timing boundaries](coordinator/TIMING.md).
- [Tail diagnosis](coordinator/results/tail-history.json), [final policy contracts](coordinator/noise-holds-contract.md), [package validation](coordinator/results/noise-package.json) and [integration history](coordinator/STATUS.md).
- [Independent acceptance](agents/100/ACCEPTANCE.md) and [worker accounting](agents/100/accounting.json). All failed experiments and provenance gaps remain in their original records, including the overwritten early development plan, missing pre-output plan, retrospectively documented resume, and explicit host/source-label corrections. They are not retroactive freezes.

[Source reconstruction patches](coordinator/reconstruction/README.md) preserve the generic DSP Lab headers, both wrapper variants and diagnostic transport after temporary stages expire. All 57 reconstructed target byte hashes were checked. No vendor binary or generated audio is bundled.

The final candidates are research artifacts on `codex/oversampling-efficiency-round4`. A production change requires further reference, performance, failure-path and target qualification.
