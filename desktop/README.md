# FATSTACK macOS VST3

This VST3 wraps `plugins/Fatstack/src/Fatstack.cpp` directly. The MPC DSP, parameter IDs/order, and seven factory presets are shared. The desktop editor provides standard controls; the MPC touch skin remains specific to MPC hardware.

Dependencies: JUCE 8.0.12 (commit `29396c22c93392d6738e021b83196283d6e4d850`), MPC Plugin SDK (commit `c2a720c87dd68cec2d95fe0382099f9b279c3707`), CMake >= 3.22, Ninja, and Apple's command-line tools. JUCE is available under AGPLv3 or a commercial JUCE licence; see JUCE's `LICENSE.md`. The shared DSP also adapts BSD-3-Clause fastapprox math, with the complete notice packaged under VST3 `Contents/Resources/Content/THIRD_PARTY_NOTICES.txt` and MPC `Content/THIRD_PARTY_NOTICES.txt`. The desktop wrapper does not change the MPC build or its dependencies.

Install the pinned Python dependency from `requirements-dsp-lab.txt` first,
using the same interpreter that CMake discovers. Desktop uses the canonical core
and does not require CMSIS-DSP.

From the repository root, with CMake and Ninja on PATH:

```sh
cmake -S desktop -B build-mac -G Ninja \
  -DJUCE_DIR=/absolute/path/to/JUCE \
  -DMPC_SDK_DIR=/absolute/path/to/mpc-plugin-builder-sdk \
  -DCMAKE_BUILD_TYPE=Release \
  '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' \
  -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
cmake --build build-mac --target FATSTACK_VST3 -j 6
codesign --force --deep --sign - build-mac/FATSTACK_artefacts/Release/VST3/Fatstack.vst3
codesign --verify --deep --strict build-mac/FATSTACK_artefacts/Release/VST3/Fatstack.vst3
cmake --build build-mac --target FatstackValidate -j 6
build-mac/FatstackValidate_artefacts/Release/FatstackValidate \
  "$PWD/build-mac/FATSTACK_artefacts/Release/VST3/Fatstack.vst3"
```

On this Mac, the command-line tools do not locate the SDK's C++ standard headers automatically. Set this before configuring/building if you see `'algorithm' file not found`:

```sh
export CPLUS_INCLUDE_PATH=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1
```

The final signing step follows JUCE's metadata generation so that `moduleinfo.json` is included in the signature. This is a local ad-hoc signature.

To install, copy `Fatstack.vst3` into `~/Library/Audio/Plug-Ins/VST3/`, then rescan plugins in your DAW. The build does not install automatically.

## Offline comparison host

`cmake --build build-mac --target FatstackRender -j 6` builds the offline VST3 host. It supports `--plugin /absolute/Plugin.vst3 --list`, or `--input /absolute/input --output /absolute/output --plan /absolute/plan.json` for fresh-instance rendering. Plan parameter values are normalized (0..1), keyed by stable ID or displayed name. Optional `--sample-rate` (8000..192000, default 44100) and `--block-size` (1..8192, default 128) control processing; every input must match the selected rate. Output is float32 stereo with exact input boundaries and no normalization or latency compensation. Reports preserve control values, plugin identity, rate, block size, and reported latency. A case may also contain ordered `events` with zero-based integer `frame` and normalized `parameters` objects. The host applies events immediately before that sample by splitting processing blocks at event boundaries. This is a host-block scheduling test, rather than a VST3 intra-block parameter-queue test. Warmup cycles retain initial controls and do not replay events.

See the [comparison workflow](../docs/COMPARISON.md) and [current matching summary](../docs/RESEARCH.md).

### Gain state regression

The current Gain mapping uses −36…+36 dB internally. Saved plain-value XML and MPC chunks retain their level within Float precision; external normalized automation and host-normalized snapshots change meaning outside the center and cannot be identified automatically. Reference controls in the study are normalized; these units do not assert its displayed dB labels. See [Gain validation](../measurements/gain-mapping-2026-12-18/REPORT.md).

```sh
cmake --build build-mac --target FatstackGainStateTest -j 4
build-mac/FatstackGainStateTest_artefacts/Release/FatstackGainStateTest /tmp/fatstack-gain-state.json
```

This exercises legacy XML, normalized Gain transport, unchanged non-Gain mapping and canonical/adapter audio. The MPC host runner accepts `--old-gain-baseline /absolute/old-17-parameter.dylib` to run native and sanitizer migration regressions against an actual earlier 48-span build.

### Color regression

The 1.1 Color update retains the Gain state contract above. Run the standalone arithmetic, forcing and sleep/resume checks with:

```sh
python3 plugins/Fatstack/tests/run_color_regressions.py \
  --sdk-framework /path/to/mpc-plugin-builder-sdk/framework \
  --sanitizers --negative-controls
```

No reference plugin is needed for these tests. Full reference comparisons and their remaining limits are recorded in the [Color validation report](../measurements/color-correction-2026-12-18/README.md).
