# Experiment and measurement index

Read [the current sound summary](../docs/RESEARCH.md) first. This table is chronological research navigation, not a count of independent experiments. Historical status is preserved; later qualification supersedes older mismatch counts.

| Study | Outcome at that checkpoint | Important finding |
| --- | --- | --- |
| [tuning](../measurements/tuning-2026-12-14/README.md) | Historical fit | Seven-coefficient tuning improved held-out features but retained large level errors; model prediction was not a compiled-plugin result. |
| [initial-equivalence](../measurements/equivalence-2026-12-14/README.md) | Historical baseline | 441/441 non-silence cases failed 1e-6 FS peak; repeated-render controls passed. Initial 0.1 behavior, superseded by later models. |
| [model-v2](../measurements/model-v2-2026-12-14/README.md) | Historical implemented model | New measured signal path sharply reduced level error; complete waveforms still differed. |
| [float-and-gain](../measurements/sample-accuracy-2026-12-14/README.md) | Historical refinement | Float arithmetic and Gain automation refinements; exact matching was not achieved at this checkpoint. |
| [knee-and-reconciliation](../measurements/sample-accuracy-2026-12-15/README.md) | Historical refinement | Color-dependent limiter knee and DSP/skin reconciliation; different raw and skin version numbers describe distinct components. |
| [refinement-v4](../measurements/refinement-v4-2026-12-15/README.md) | Historical refinement | HP/startup and dynamics improvements with retained per-rate and per-case regressions; guarded Color candidate rejected. |
| [refinement-v5](../measurements/refinement-v5-2026-12-15/README.md) | Historical refinement | Per-stage activity and recovery work; rejected arithmetic alternatives retained. |
| [refinement-v6](../measurements/refinement-v6-2026-12-15/README.md) | Historical refinement | Measured HP arithmetic improved fresh whole-plugin scores; general Color law remained unresolved. Cross-architecture equality did not hold. |
| [five-round1](../measurements/parallel-agents-2026-12-17/README.md) | Rejected / research only | Five experiments: Color precision/scheduling, compressor interpolation, limiter math and recurrence acceleration. No general production promotion. |
| [five-round2](../measurements/parallel-agents-round2-2026-12-17/README.md) | Targeted fix; historical | Long-idle control-wake fix improved fresh targets; full replacement and four alternative hypotheses rejected. |
| [twenty-round1](../measurements/twenty-agents-2026-12-17/README.md) | Targeted fix; historical | Short-initial-silence recovery progressed through fresh tests, actual wrappers and runtime checks; remaining Color differences retained. |
| [twenty-round2](../measurements/twenty-agents-round2-2026-12-17/REPORT.md) | Prototype / rejections | Wide Gain endpoints helped; state migration and general integration remained separate. Full candidate table preserves all decisions. |
| [twenty-round3](../measurements/twenty-agents-round3-2026-12-17/REPORT.md) | No candidate accepted | Nineteen source trials plus spectral diagnosis; off-rate HP/decay ideas failed fresh validation despite passing screening. |
| [perceptual-round4](../measurements/perceptual-round4-2026-12-17/REPORT.md) | Prototype / heuristic screen | Twenty experiments and a separate Wide identity; fresh proxy improvement was not a listening or inaudibility result. |
| [wide-prototype](../experiments/fatstack-wide-desktop/README.md) | Historical experimental implementation | Separate CnFw desktop identity and schema; not the current released CnFs MPC wrapper. |
| [control-replay](../experiments/control-replay-optimization/README.md) | Experimental; timing gate fails | Exact audio versus experimental H3, not versus the reference. Faster medians do not waive retained deadline/headroom failures. |
| [color-arithmetic](../experiments/color-arithmetic-screens/README.md) | Both candidates rejected | Two six-record precision hypotheses fail their predeclared gain/regression screen; distinct from the later qualified Color fix. |
| [color-round1](../measurements/color100-2026-12-18/README.md) | No candidate accepted | 100 tasks; 127 complete model screens. Conditional stationary fits do not establish autonomous processing from reset. |
| [color-round2](../measurements/color100-round2-2026-12-18/README.md) | All 102 candidates rejected | 100 tasks, 102 complete screens; source patches reconstruct their screened hashes but no Color model was promoted. |
| [color-round3](../experiments/color300-2026-12-18/README.md) | Conditional research / Gain finding | 100 numbered tasks and overlapping conditioned predictions; Gain transport corrected, Color still unresolved at this public-host checkpoint. |
| [gain-mapping](../measurements/gain-mapping-2026-12-18/REPORT.md) | Qualified historical correction | Normalized Gain 48-to-72 dB span correction: 6/42 to 41/42 complete peak passes; one wake error remained then. Compatibility caveats preserved. |
| [color-correction](../measurements/color-correction-2026-12-18/README.md) | Qualified intermediate correction | 102 weak active regions exact, with full startup/tails retained and broader remaining errors; superseded by final full-record matching. |
| [binary-refinement](../measurements/binary-refinement-2026-12-18/README.md) | Qualified intermediate correction | 102 Color and 42 Gain full native timelines exact; 113/141 broad exact. Follow-up resolves the finite-panel remainder. |
| [final-matching](../measurements/binary100-refinement-2026-12-18/README.md) | Final matching qualification | 285/285 native and 81/81 actual Mac VST3 exact; additional holdout panel 26/27, retaining the nonfinite 384 kHz reference case. |
| [cmsis-oversampling](../experiments/cmsis-oversampling/REPORT.md) | Measured FIR optimization; later adopted on ARM64 in 1.3 | Exact frozen-wrapper output in the native/MPC cohort; 21.8–24.4% lower standalone MPC processing time at 2x–8x. Historical experiment status remains frozen. |
| [adaptive-oversampling](../experiments/adaptive-oversampling/README.md) | Not qualified; selector unchanged | Lower factors save native CPU, but no original automatic case using them passes the declared fidelity screen. Whole-core clocks and state-reset transitions need attention; the mistaken MPC rate-cap diagnosis is corrected in ERRATA. |
| [stable-oversampling](../experiments/stable-oversampling/README.md) | Opt-in native technical gates pass; not promoted | Shared base-rate core and bounded limiter FIR replay preserve tested1x/state contracts. Conservative Auto passes186/186 comparisons,85 using2x; native CPU improves in lower-risk cases. Listening and MPC execution remain open. |
| [adaptive-ceiling-swarm](../experiments/adaptive-ceiling-swarm/README.md) | 100 workers complete; no promotion | Fused linear-path candidates reduce quiet native CPU to1.25–1.28x released1x, but driven inputs remain3.3–3.5x.48/48 same-input screens pass; ceiling/state integration, independent fidelity, MPC and listening qualification remain. |
| [oversampling-near1x-round2](../experiments/oversampling-near1x-round2/README.md) | 100 workers complete; no promotion | CMSIS Float32 and control-work reductions lower native 8x cost to about 1.16x released 1x on quiet and 1.68–1.73x on driven stereo; 400 paired comparisons retained. Independent longer-reference checks do not establish consistent fidelity gains over 1x; shared integration, MPC and listening gates remain. |

## Release records and evidence availability

[1.1 validation](releases/1.1.0/README.md) · [1.0 validation](releases/1.0.0/README.md) · [OpenMPC history](releases/openmpc/README.md) · [Documentation provenance](documentation-history/README.md) · [Local-only lifecycle-round recovery note](session-history/2026-12-17-lifecycle.md)

No recordings were rendered, rescored or listened to when generating this index. Catalog file sizes/counts describe retained checkout files, not capture coverage. Machine evidence keeps original paths and hashes. See [archive guidance](README.md) for missing-audio and overlapping-panel limits.
