# Oversampling near 1× CPU: second 100-agent round

The prior study was merged and pushed to main at
`047ce3869da08f6ff536486acb15ace0867f4a29` before this round. Its two GitHub
CI runs passed. This second round remains research on
`codex/oversampling-near1x-round2`; production defaults and dependency pins are
unchanged.

## What this round establishes

CMSIS Float32 resampling and removing duplicated control calculations reduce
native total CPU substantially. The serial comparisons below include direct
released-1× and fixed-factor baselines.
**Consistently better fidelity than 1× at close-to-1× CPU is not established.**
The response of the existing oversampling filters is part of the problem.

The [independent longer-reference comparison](agents/086/result.json) evaluates
actual wrapper outputs against a clipper projection using captured limiter
inputs, knees and gains. All 20 same-factor 8× preservation screens pass, yet
only busy transients improve over 1× against that projection:

| Original input | RMS error improvement over 1× |
| --- | ---: |
| Quiet bass | −3.95 dB |
| Busy transients | +1.91 dB |
| Quiet to hot | −0.19 dB |
| Silence and wake | −3.77 dB |

Positive means less error. The quiet-case errors are already small; these
numbers are not audibility judgments. The longer reference has a different
cutoff, support and 128-frame offline latency, with explicitly declared
96-frame analytical padding beside raw results. It is a qualified clipper
projection, not an absolute oracle for the entire compressor/plugin. Independent
[Fourier checks](agents/082/result.json) and
[two-tone checks](agents/083/result.json) support the finding that old-filter
passband bias matters. Preserving the old 8× result alone cannot prove the goal.

## CPU measurements

The serial tournament retains 110/110 same-factor engineering screens. The two
leaders then pass 80/80 screens across selected 1×/2×/4×/8×, five inputs and
128/511-frame callbacks; twenty 1× records are word-exact to the same-topology
baseline. These overlapping reused cohorts are not independent listening trials.

| Candidate, selected 8× | Quiet bass | Busy transients | Quiet to hot | Silence/wake | Mono hot |
| --- | ---: | ---: | ---: | ---: | ---: |
| Output-copy removal | 1.155× | 1.726× | 1.734× | 1.473× | 1.415× |
| Uniform-region clipping | 1.178× | 1.683× | 1.685× | 1.477× | 1.411× |

These are whole-plugin process CPU ratios against **released 1×**, aggregating
four paired repeats at each callback size on native Apple ARM64 macOS / 48 kHz.
Selected 2× costs about 1.15–1.27× across the two candidates and five profiles;
selected 4× about 1.13–1.42×. Lower cost does not prove the higher ceiling's
quality. Actual selected-factor work, detection, histories and transitions count.
Auto Gain is off, Mix is 100%, Output trim is 0 dB; setup is excluded.

[All 400 direct comparisons and callback tails](coordinator/CPU_RESULTS.md)
retain each fixed-factor baseline, raw pairs and individual callback samples'
local paths/hashes. The fixed 1×/2×/4×/8× baselines use the **earlier F64
limiter-island implementation**, rather than kernel-matched new fixed backends
or released full-core factors. Those speed ratios combine backend changes with
adaptation; they do not isolate controller savings. The released 1× comparison
is the actual product. No machine-wide exclusivity was established; campaign
workers were held, with no concurrent campaign builds/renders.

Earlier [interim pairs](coordinator/results/interim-cpu.json) and
[second interim pairs](coordinator/results/interim2-cpu.json) remain intact.

## Useful candidates and retained failures

- Actual CMSIS Float32 resampling, integrated adaptive ceilings/legacy-state
  dispatch, lookup clipping and exact knee hoisting are runnable native
  candidates. See [integrated quality](coordinator/results/composed-quality.json)
  and [knee hoisting](coordinator/results/knee-hoist-quality.json).
- Exact mono-state sharing helps only eligible identical-channel histories;
  divergence handling is tested. [Worker 075](agents/075/result.json) retains
  omitted-state-copy negative controls. The original asymmetric stereo cases
  stay in the CPU cohort alongside an explicit mono case.
- Deferred base-rate clipping, bounded hotness proxies and uniform SIMD region
  shortcuts preserve tested outputs. See [bounded proxy](coordinator/results/bounded-proxy-quality.json)
  and [uniform clipping](coordinator/results/uniform-clip-quality.json).
  Skipped arithmetic can change floating-point exception status flags; no
  status/trap equivalence is claimed.
- Plain residual subtraction, proposed short/halfband filters, minimum-phase
  and IIR paths, split-band omission, and tested pruning rules fail retained
  witnesses. The worker table links each actual result; repeating these
  unchanged is not a new experiment.
- [Worker 058](agents/058/result.json) retains nine block-size comparison
  failures near the knee. Other passing cohorts do not erase them or establish
  that the new backend caused them.

## Limits before product integration

[Shared-code reconstruction](agents/081/result.json) found conflicting patches
and incomplete package/API consolidation. [The default-build audit](agents/087/result.json)
found compiled-out build failures in two private stages; the production default
and 67 UI/schema hashes pass. Private prototypes are not installed production
backends. Reusable components must be consolidated and qualified in DSP Lab.

32-frame product latency, old-project fixed processing, factory Output trim
and the 17 parameter IDs remain contracts. Native ARM builds are compilation
checks; there is no new MPC execution, controlled listening, installation or
restart in this round. No numerical CPU cutoff or hearing threshold was
approved. [Next steps](coordinator/NEXT_STEPS.md) prioritize a declared fidelity
objective and a complete composed implementation.

## Scope and evidence

The user wants selected 2×/4×/8× to act as adaptive ceilings without another
toggle, improving fidelity over released 1× while keeping **total** CPU close
to 1×. Existing projects must retain fixed full-core processing. All clocks
include detector/history/transitions/dispatch and output processing; setup is
excluded and no costs are subtracted.

[Final acceptance audit](agents/100/ACCEPTANCE.md) · [All-worker table](agents/100/WORKERS.md) · [Exact accounting](agents/100/accounting.json)

[100 assigned questions](tasks.json) include implementations, falsification,
replication and audits; they are not 100 independent algorithms or listening
trials. Three initial agents, coordinator 100 and its 96 children constitute
100 completed actual agents, excluding the root. The four available slots require
bounded batches. Exact canonical names are retained in [root launches](launches.json)
and [child launches](agents/100/launches.json). Task 043 was prospectively amended;
its original question and the reason remain in the manifest. The manifest keeps
the prospective assignments; actual completion statuses are in the table/logs.

Every primary comparison keeps complete stereo records, with no fitted gain,
delay, normalization or selected-sample deletion. Engineering screens are not
hearing thresholds. Sources, commands, scalar metrics and artifact hashes are
retained; generated audio, binaries and dense vectors stay local. The SDK,
shared DSP Lab checkout, production files, prior study and pins remain unchanged.
