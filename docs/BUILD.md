# Building Fatstack

Fatstack has an MPC release wrapper and a macOS VST3 wrapper around the shared
DSP. Building a plugin does not install it or modify an existing project.

## MPC plugin

Install Git, Python 3 and the SDK's supported compiler tools. Clone the source
and the [MPC Plugin SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk),
then run from the Fatstack repository:

```sh
git clone https://github.com/freqheads/fatstack-mpc.git
git clone https://github.com/inmusic-software/mpc-plugin-builder-sdk.git
cd fatstack-mpc
```

Install the [pinned Python tools](DSP_LAB.md) in a virtual environment, then:

```sh
git clone https://github.com/ARM-software/CMSIS-DSP.git ../CMSIS-DSP
git -C ../CMSIS-DSP checkout 6c27d38bd524ad829e20b2f95d6e792bea6b9b52
python scripts/build_mpc.py --sdk ../mpc-plugin-builder-sdk --cmsis ../CMSIS-DSP
```

The normal build uses adaptive limiter-only oversampling, with CMSIS f32
FIR kernels on native, ARM32 and ARM64. Pass the pinned `--cmsis` checkout.
New instances and all factory presets still start at 1×. The selected 2×/4×/8×
value is a ceiling; the tonal/dynamics core stays at host rate. The previous
whole-core graph remains available with `--legacy-whole-core-oversampling`;
that comparison profile can omit `--cmsis` for the legacy FIR backend.
The CMSIS source must be a Git checkout at the exact revision above. The runner
uses the SDK Zig compiler and writes `build/fir-backends.json` with the policy
and C build commands. It does not modify the SDK.

The runner stages the release project in a new `build-mpc/Fatstack` directory,
builds and validates it, and runs the meter-aware native host. Choose a fresh
`--stage` path for a separate build. Build the release from
`mpc-skin/plugins/Fatstack`; the root `plugins/Fatstack` project is the
four-control DSP reference, not the 17-parameter MPC interface.

Record the SDK commit when qualifying a build. SDK setup and target details are
in its [building guide](https://github.com/inmusic-software/mpc-plugin-builder-sdk/blob/main/docs/building.md).
Build on a supported development computer; on-device MPC compilation is unverified.

## macOS VST3

Follow the [desktop build guide](../desktop/README.md) for pinned JUCE/SDK
revisions, universal architecture flags, signing, validation and Gain-state
checks. The build produces a local ad-hoc-signed plugin and does not install it.

## Test and install

Use the [developer checks](DEVELOPMENT.md) before packaging a source change.
For MPC installation, copy the complete generated `FreqHeads - VST - Fatstack`
folder into `VST2 Plugins` at the root of your USB/SD drive and follow the
[user guide](USER_GUIDE.md#installation). Save projects before restarting the MPC app.

The 1.2 release has user-reported UI verification on MPC XL (Gen2), OS 3.11.0.12.
Build/validator success does not establish Gen1 compatibility or reference
sample equality on ARM hardware. [Release evidence](../measurements/releases/1.2.0/README.md)
records exactly which package was tested.

## Processing profiles

The standard command above enables the measured adaptive-ceiling implementation.
There is no additional Adaptive switch. 1× remains native processing; 2×/4×/8×
permit limiter-only oversampling up to the selected factor. The controller can
use a native route when its signal/history bounds permit it. It does not yet
choose intermediate factors between native and the selected ceiling.

`--experimental-auto-oversampling` remains an alias for the normal build.
`--experimental-limiter-island` selects a fixed limiter-only comparison graph;
`--legacy-whole-core-oversampling` selects the previous graph. These options are
mutually exclusive and are developer comparisons, not new user controls.
Legacy saved chunks retain their graph; new chunks record the chosen graph.
All profiles preserve the 17-parameter skin and reported 32-frame latency.

The [adaptive defaults validation](validation/adaptive-defaults.json) records
this integration's checks. Earlier hardware timings are standalone MPC XL
measurements, not in-app acceptance of this new build. Listening, high-frequency
response/startup limitations, ARM32 execution and loaded-project deadlines remain
separate checks; see [research limits](RESEARCH.md). Building does not install,
restart, release or mark a new package device-verified.
