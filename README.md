# Fatstack: Harmonic Fattener for MPC and VST3

Add weight, warmth, and punch to drums, bass, synths, and full mixes. Fatstack by FreqHeads combines saturation, compression, and tone shaping in a straightforward stereo effect for MPC hardware and macOS VST3.

![Fatstack MPC interface preview](mpc-skin/skin-preview.png)

*MPC interface preview.*

## Shape your sound

- **Fatness** adds body, density, and saturation.
- **Color** shapes the tone, brightness, and bite.
- **Gain** controls how hard the signal drives the effect.

On MPC, **Mix** blends the effect with your original signal, **Auto Gain** helps balance the level, and **Output** sets the final volume. **Oversampling** helps reduce unwanted high-frequency artifacts when you push the effect harder. It starts at 1×; 2×, 4×, and 8× are optional.

Tested on MPC XL (Gen2), MPC OS 3.11.0.12. The 1.1.0 hardware check covers the UI, audio, controls, presets, popups, Q-Links and project save/reload. Gen1 hardware is unverified.

## Get Fatstack

- **MPC:** [Download the MPC plugin](https://github.com/cjnolet/fatstack-mpc/releases).
- **macOS VST3:** [Download the universal Mac VST3](https://github.com/cjnolet/fatstack-mpc/releases/tag/fatstack-mpc-v1.1.0) or [build from source](desktop/README.md).

### Install on MPC

Requires **MPC OS 3.10.1 or later** with External Plugin Support.

1. Download and extract the MPC package.
2. Copy the complete `FreqHeads - VST - Fatstack` folder into `VST2 Plugins` at the root of your USB or SD drive.
3. In **Preferences → Enhancements (Beta)**, enable **Enable Enhancements** and **External Plugin Support**.
4. Save your project, restart the MPC app, and choose Fatstack from **External Plugins** in an insert effect slot.

## Quick start

Add Fatstack to a track or bus. Start with modest Fatness and Color near zero, then raise Fatness for more body and add Color to taste. Adjust Output to match the level when comparing with bypass. On MPC, lower Mix to blend a stronger effect with the dry signal.

## More information

- [User guide](docs/USER_GUIDE.md)
- [Build from source](docs/BUILD.md)
- [Release notes](RELEASE_NOTES.md)
- [Current original-binary matching results](measurements/binary100-refinement-2026-12-18/README.md)

[MIT license](LICENSE) · [Third-party notices](plugins/Fatstack/Content/THIRD_PARTY_NOTICES.txt)

## DSP experiments

Development measurements use [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab).
See [experiment setup and usage](docs/DSP_LAB.md) for the pinned installation,
existing commands, and contribution guidance. Released plugins install normally
without DSP Lab.
