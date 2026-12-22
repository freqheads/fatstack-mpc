# Optional FIR optimization study

This study compares the released circular FIR with two optional double-precision
backends: DSP Lab’s order-preserving block FIR and Arm CMSIS-DSP’s f64 FIR and
decimator. The normal build still uses the released backend. The nonlinear core,
coefficient design, control schema, Float conversion boundaries and reported
32-frame wrapper latency are unchanged.

Read [the results](REPORT.md) before considering adoption. These tests compare
against the frozen Fatstack wrapper, not directly against Sausage Fattener.
Exact output in the declared cohort preserves that baseline; it does not prove
universal identity, listening acceptance or real-time scheduling performance.

## Reproduce locally

Use an explicit checkout of the official Apache-2.0 CMSIS-DSP revision
`6c27d38bd524ad829e20b2f95d6e792bea6b9b52`. No dependency is downloaded by the
build helper. Obtain the unmodified Fatstack wrapper source at commit
`8f9905d11f3e336118757c56b58e68e54447d4ae` in another checkout.

```sh
python3 -m venv .venv-cmsis
.venv-cmsis/bin/python -m pip install -r experiments/cmsis-oversampling/requirements-dsp-lab.txt
.venv-cmsis/bin/python experiments/cmsis-oversampling/build_variants.py \
  --sdk /absolute/mpc-plugin-builder-sdk \
  --cmsis /absolute/CMSIS-DSP \
  --baseline-source /absolute/frozen/mpc-skin/plugins/Fatstack/src \
  --output /absolute/fresh/native-results
```

The native recipe is for macOS ARM64 with Apple command-line tools. It builds
four libraries and the standalone `host`. Run correctness before timing:

```sh
/absolute/fresh/native-results/host compare \
  /absolute/fresh/native-results/fatstack-frozen.dylib \
  /absolute/fresh/native-results/fatstack-legacy.dylib \
  /absolute/fresh/native-results/fatstack-ordered.dylib \
  /absolute/fresh/native-results/fatstack-cmsis.dylib
```

Repeat that command with `benchmark` in place of `compare`, with no competing
builds or renders. Redirect stdout to separate JSON files; retain stderr and
check the exit status. `--sanitizers` instruments all four libraries, the host
and the CMSIS C objects for correctness checks; never use those timings.

For an MPC XL cross-build, add `--target mpc-a55`. The recipe uses the SDK’s
existing Zig environment with `aarch64-linux-gnu.2.31` / `cortex_a55`. Set
`ZIG_GLOBAL_CACHE_DIR` and `ZIG_LOCAL_CACHE_DIR` to writable temporary folders
when the default compiler cache is unavailable. Output libraries have `.so`
extensions. The Linux host has a ten-minute process watchdog. Cross-building
neither transfers nor runs anything on the MPC. Device execution needs explicit
permission and the official SDK transport, with an explicit exception for this
standalone benchmark; it is not a plugin installation.

## Implementation boundaries

`FATSTACK_FIR_BACKEND` is a compiler-only switch: 0 (default) is the original
FIR, 1 uses `dsp_lab::runtime::FirF64`, and 2 uses `CmsisFirF64`. Shared kernels,
polyphase mechanics, build support and timing primitives live in DSP Lab.
Fatstack owns its filter coefficients, topology, ABI host, fixtures and policy.
The production dependency pin is unchanged; only this study uses the optional
experimental pin above.

All variants use `-O2 -ffp-contract=off -fno-fast-math`. CMSIS’s reversed
coefficient convention and phase-zero decimator are adapted explicitly. The
f64 interpolator is a bank of ordinary FIRs; CMSIS has no f64 interpolator at
this pin. Its f64 FIR has AArch64 NEON code; its f64 decimator uses unrolled C.

FIR conversion uses chunks of at most 64 base-rate frames, while the nonlinear
core retains its original full-block call boundaries. The diagnostic scratch
counter reports coefficient, history and sample-buffer vector capacity bytes;
it excludes kernel/container objects, allocator overhead, existing Float
workspaces and the rest of the plugin. It is not process memory usage.

`PLAN.json` retains the declared cohort and acceptance policy. Scalar reports,
build commands and source/binary hashes are retained in `results/`. No audio,
firmware or proprietary reference plugin files are required or committed.
