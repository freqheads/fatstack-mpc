# Usage and installation

Read the checkout's `docs/USER_GUIDE.md` for current controls and
`RELEASE_NOTES.md` for the intended version. Use `tested.json` and the matching
release record under `measurements/releases/` for hardware verification.

## Explain the controls

Start with modest Fatness, Color near zero and Output at 0 dB. Fatness adds
density/saturation/compression; Color shapes tone and the limiting behavior;
Gain changes the wet processing drive. Match Output level when comparing bypass.

On MPC, Mix blends dry/wet, Auto Gain optionally smooths RMS compensation, and
Output sets the final level. Auto Gain is not a limiter or a loudness standard.
New instances and seven factory presets use 1× oversampling, Auto Gain Off and
Mix 100%. Higher oversampling trades more processing work for less aliasing.
The desktop interface exposes the four core controls, not all MPC features.

## Install the requested artifact

Use the intended official release from
https://github.com/freqheads/fatstack-mpc/releases. Verify the package and
checksums against its release record; do not substitute an experimental Wide
bundle or SDK four-control reference project for the MPC release.

For MPC OS 3.10.1+, extract the package and copy the complete
`FreqHeads - VST - Fatstack` folder into `VST2 Plugins` at the root of the chosen
USB/SD drive. Enable **Preferences → Enhancements (Beta) → Enable Enhancements**
and **External Plugin Support**. Save the current project before the required
MPC app restart and load the effect from External Plugins. Carry out only the
installation/restart the user actually requested; otherwise provide these steps.

For macOS, copy the intended VST3 bundle into
`~/Library/Audio/Plug-Ins/VST3/` and rescan the DAW. Locally ad-hoc-signed builds
are not notarized release signatures. Building alone does not install the bundle.

Fatstack 1.1 has user-reported functional verification on MPC XL (Gen2),
OS3.11.0.12. Gen1 and measured hardware CPU benchmarking remain unverified.
Check current records before repeating these claims for a later release.

After an authorized install, check audio, all relevant controls/presets,
popups/Q-Links where present, meter recovery and project save/reload. Record the
exact artifact and distinguish user-reported results from checks actually run.
