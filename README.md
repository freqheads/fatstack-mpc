# Fatstack: Harmonic Fattener for MPC and VST3

Make drums hit harder, give bass more weight, and push synths to the front of the mix. Fatstack is a Sausage Fattener-like saturation and compression effect that takes you from subtle density to bold, gritty distortion with just a few controls.

Use it when a sound feels thin, soft or too polite: build body and punch with Fatness, dial in brightness and bite with Color, and push Gain for more attitude. On MPC, blend with Mix and use Auto Gain and Output to compare the character at a sensible level.

![Fatstack MPC interface preview](mpc-skin/skin-preview.png)

*Interface preview composed from the plugin artwork.*

## Shape your sound

- **Fatness** adds body, density, and saturation.
- **Color** shapes the tone, brightness, and bite.
- **Gain** controls how hard the signal drives the effect.

On MPC, **Mix** blends the effect with your original signal, **Auto Gain** helps balance the level, and **Output** sets the final volume. **Oversampling** helps reduce unwanted high-frequency artifacts when you push the effect harder. It starts at 1×; current source builds use optional adaptive ceilings of 2×, 4×, and 8×.

Version 1.3.0 is user-verified on MPC XL (Gen2), MPC OS 3.11.0.12, after installing the exact published package and restarting the app. This is a user-reported normal-use smoke test. Earlier releases retain their more detailed checklists; Gen1 hardware remains unverified. [Device verification](measurements/releases/1.3.0/DEVICE-VERIFICATION.json).

## Get Fatstack

- **MPC:** [Download the MPC plugin](https://github.com/freqheads/fatstack-mpc/releases).
- **macOS VST3:** [Download the universal Mac VST3](https://github.com/freqheads/fatstack-mpc/releases/tag/fatstack-mpc-v1.3.0) or [build from source](desktop/README.md).

### Install on MPC

Requires **MPC OS 3.10.1 or later** with External Plugin Support.

1. Download and extract the MPC package.
2. Copy the complete `FreqHeads - VST - Fatstack` folder into `VST2 Plugins` at the root of your USB or SD drive.
3. In **Preferences → Enhancements (Beta)**, enable **Enable Enhancements** and **External Plugin Support**.
4. Save your project, restart the MPC app, and choose Fatstack from **External Plugins** in an insert effect slot.

## Quick start

Add Fatstack to a track or bus. Start with modest Fatness and Color near zero, then raise Fatness for more body and add Color to taste. Adjust Output to match the level when comparing with bypass. On MPC, lower Mix to blend a stronger effect with the dry signal.

## Signal chain

The shared audio core processes the stereo signal in this order:

```mermaid
flowchart LR
    I[Input] --> H[Two high-pass filters]
    H --> E[Color EQ]
    E --> G[Gain]
    G --> C[Stereo-linked compression]
    C --> M[Fatness makeup]
    M --> L[Soft limiting]
    L --> O[Output trim]
```

Fatness controls compression and makeup; Color shapes the EQ and limiter knee.
Current MPC source builds add optional adaptive oversampling around the soft
limiter, Auto Gain on the wet signal, and an aligned dry/wet Mix. The tonal EQ
and compression stay at host rate; 1× remains the default. The published 1.3.0
package uses the earlier fixed whole-core oversampling path. On MPC, Output trim follows Mix; the dry and
wet paths share the declared 32-frame latency. The desktop wrapper exposes the
four core controls.

## Close to Sausage Fattener

Fatstack is very close sonically to Sausage Fattener. In the final qualification,
all 285 native and 81 Mac VST3 recordings matched sample for sample under the
tested conditions. The panels overlap; this is not an exhaustive identity claim.

![Summary of measured Fatstack and Sausage Fattener matching](docs/images/closeness-summary.png)

[Comparison details and remaining limits](docs/RESEARCH.md).

## More information

- [User guide](docs/USER_GUIDE.md)
- [Build from source](docs/BUILD.md)
- [Release notes](RELEASE_NOTES.md)
- [Developer guide](docs/DEVELOPMENT.md)
- [Sound and validation](docs/RESEARCH.md)
- [Research archive](measurements/README.md)
- [All documentation](docs/README.md)

[MIT license](LICENSE) · [Third-party notices](plugins/Fatstack/Content/THIRD_PARTY_NOTICES.txt)

## DSP experiments

Development measurements use [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab).
See [experiment setup and usage](docs/DSP_LAB.md) for the pinned installation,
existing commands, and contribution guidance. Released plugins install normally
without DSP Lab.

## Fatstack assistant skill

The [Fatstack skill](skills/fatstack/SKILL.md) helps with controls, installation,
builds, development and comparisons with Sausage Fattener. To install it for
Codex, copy the versioned skill folder into your local skills directory:

```sh
mkdir -p ~/.codex/skills
cp -R skills/fatstack ~/.codex/skills/
```

If a Fatstack skill is already installed, compare it before replacing it. Start
a new Codex session to discover the skill, then ask, for example:

> Use $fatstack to build and validate the MPC plugin.

> Use $fatstack to help me compare Fatstack with Sausage Fattener.

The skill requires **DSP Lab for all reusable infrastructure components**.
Shared capture, signal, audio I/O, metrics, temporary-storage and experiment
mechanisms belong in DSP Lab; Fatstack-specific DSP, recipes, mappings and
acceptance policies stay here. [Tooling setup](docs/DSP_LAB.md) describes the
pinned dependency. Ordinary plugin users do not need DSP Lab or Python.

Developer reference: [shared runtime DSP integration](docs/RUNTIME_DSP.md).
