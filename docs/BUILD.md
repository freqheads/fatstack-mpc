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

The 1.3 release uses CMSIS f64 on ARM64 and the existing FIR on ARM32.
Omitting `--cmsis` selects the existing FIR on every target, for comparison.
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

## Experimental automatic oversampling

The [limiter-island study](../experiments/stable-oversampling/README.md) provides
an opt-in prototype that keeps the legacy tonal/dynamics core at host rate.
`--experimental-limiter-island` selects its manual variant;
`--experimental-auto-oversampling` selects the conservative automatic 2×/8×
variant and implies the island. Both can be combined with `--cmsis` in the
existing build command and a fresh `--stage`. Omit both for the released graph.

The schema and skin are unchanged for this technical study: parameter 4 at zero
is Off/1×, and any nonzero request enables Auto in the automatic profile. The
four old labels are not a finished Auto interface. The study records native
fidelity/CPU checks and remaining listening, ARM execution and hardware limits.
These flags do not publish, install or restart anything.
