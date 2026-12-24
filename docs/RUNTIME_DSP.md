# FATSTACK and shared runtime DSP

FATSTACK composes the header-only [DSP Lab runtime API](https://github.com/freqheads/dsp-lab/blob/e7ed8b6bdfff04e5ea280a23a2f020f4bece1d47/docs/RUNTIME_DSP.md).
This extraction shares processing mechanisms while retaining this plugin's sound-specific design, parameter/state contracts and signal-chain timing.

| Usage | Shared configuration | Local behavior retained |
| --- | --- | --- |
| High-pass and Color filter samples | `biquadValue<BiquadArithmetic::fused,float>`; double sequential variant for the ordinary path | Preserve current-input bias, unbiased histories, finite-output reset and coefficient/control scheduling locally. |
| Controls | Fused Float decay with stagnation snap; Float exponentiation-by-squaring for sleeping frames | Retain callback/sleep clocks and target mappings; do not replace elapsed advancement with repeated steps. |
| Compression | `compressorReduction` with inverseRatio `.1f` and local fastapprox callbacks | 10:1 curve; detector/envelope, measured decay, gain/makeup and stereo routing remain local. |
| Limiter transfer | `softClip<float>` with the existing knee | Same tanh/FMA transfer, no lookahead added; wrapper oversampling and latency stay local. |

## Build dependency

Install `requirements-dsp-lab.txt` with the Python used by the build before compiling. The pin selects immutable shared source; no sibling-checkout include fallback or copied shared headers are used. Native binaries embed the code and need no Python/DSP Lab installation on a DAW or MPC. Rebuild after upgrading the pin. Retain the existing floating-point flags and denormal behavior.

For CMake consumers, `DSPLab::runtime` works through the installed Python package or an explicit native `DSPLab_DIR`. SDK build entry points obtain the same include directory from DSP Lab. Direct compiler invocations must add `-I` followed by the directory from `dsp_lab.cpp.get_include()`. Virion Make users may instead set `DSP_LAB_INCLUDE` for a Python-free native header installation.

## Regression objective

The objective is unchanged output from the pre-extraction version on the same platform and compiler recipe. It is not a new match claim against a commercial reference plugin. The frozen source commit, settings and procedural signal recipe are in `tests/runtime_reuse.py` and `tests/runtime_reuse_probe.cpp`.

```sh
python tests/runtime_reuse.py --sdk /path/to/mpc-plugin-builder-sdk --output build/runtime-reuse.json
```

The adapter calls DSP Lab's generic immutable-source comparison API. It exports only tracked source from the specified locally available Git commit, compiles the same probe against baseline and working headers, compares the unmodified result stream byte for byte, retains hashes/commands/compiler identity and removes temporary audio/binaries. It never normalizes, aligns or fits gain. A mismatch fails the command. Keep the baseline commit available locally (fetch it explicitly when using a shallow checkout).

The declared cohort includes 8/44.1/48/96/192 kHz, automation, reset and tails. Callback sizes are 1, 37, 128 and 511 frames, compared at the same schedule. Focus additionally checks spectrum-analyzer levels and the archived limiter. This cohort does not establish universal cross-compiler/ARM output equivalence or replace real host/device and listening validation.

## Extending this integration

Prefer the same block with explicit numeric arguments or compile-time policies when a new usage shares its mechanism. Keep distinct filter topologies, transfer laws and sound-specific coefficient design distinct. Document any new selection here and in DSP Lab's runtime API, add relevant behavior checks, and rerun this oracle plus the existing plugin/wrapper tests. Preserve state IDs, reset/warmup, precision/FMA/grouping, update clocks, approximation functions, stereo linking and latency.

The default probe recipe uses the plugin's contraction setting: explicit off
for FATSTACK/Focus, compiler default for Virion/VoxShift. Use
`--fp-contract off` and `--fp-contract on` to check both modes. Delta smoothing
retains the original single expression so compiler-permitted fusion remains
possible; explicitly fused decay and separately rounded gain/filter kernels
retain their distinct policies.

Recorded local results and scope: [runtime-reuse.json](validation/runtime-reuse.json).

## MPC oversampling backend

The 1.3 release recipe selects CMSIS-DSP f64 on ARM64 (and the native validation
host), with the existing circular FIR on ARM32. A build without `--cmsis` keeps
the circular FIR on all targets. 1× bypasses the FIR in both builds. The generic
FIR, CMSIS compilation and per-target SDK flag routing live in DSP Lab; Fatstack
retains coefficients, topology and acceptance policy. See [build instructions](BUILD.md).

The [CMSIS/FIR study](../experiments/cmsis-oversampling/README.md) and its
[results](../experiments/cmsis-oversampling/REPORT.md) retain the original
experimental pin, exact-output cohorts, actual MPC XL standalone timing and
memory costs. The [1.3 release record](../measurements/releases/1.3.0/README.md)
distinguishes those experiments from checks of the actual release artifacts.

## Experimental limiter-only oversampling

The [stability study](../experiments/stable-oversampling/README.md) reuses
`PolyphaseFirF64` with the installed `CmsisFirF64` or `FirF64` backend. Fatstack
owns its normalized coefficient design, actual-limiter-input safety bound,
knee/post-stage timing and 64-frame history handover. The history contains
Fatstack-specific control metadata; no new shared kernel or copied runtime was
introduced. Default builds and the immutable DSP Lab dependency pin are unchanged.

A compile-only observer leaves the legacy base-rate core's output and state
untouched. The wrapper retains a 32-frame path delay. Off/1× and default-build
compatibility, replay versus continuous-shadow state, actual SDK-native parity
and sanitizer scope are recorded with the study. The processing path uses
prepared buffers; finite-history replay is bounded. The optional counter export
is for synchronous offline diagnostics after processing, not concurrent GUI reads.


## Adaptive limiter source builds

Normal `scripts/build_mpc.py` builds use the measured limiter-only candidate,
while new instances and factory presets remain at 1×. The shared pin in
requirements-dsp-lab.txt supplies the Float FIR, exact-plan history copy,
variation bounds, lived extrema, approximate clip evaluator and output view.
Their API contracts are in DSP Lab's docs/ADAPTIVE_RUNTIME.md. Filter coefficients,
threshold budgets, topology, timing and ceiling policy stay in Fatstack.

The build manifest records f32 limiter/f64 legacy-state objects for each target.
`mpc-skin/tests/adaptive_defaults.py` builds the ordinary profile, tests actual
state/preset/popups and adaptive lifecycle/mixing/meters, and compares complete
renders with an explicitly supplied qualified native candidate. It owns and
cleans scratch via DSP Lab. Historical source recipes and hashes stay frozen.
