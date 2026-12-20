# Fatstack user guide

Fatstack adds weight, warmth and punch through stereo saturation and peak compression. Shape the sound with Fatness and Color, blend it with Mix, and manage level with Auto Gain, Output and stereo peak meters. Oversampling helps reduce aliasing when pushing the effect harder.

## Quick start

Insert Fatstack on a track or bus, start with modest Fatness and Color near zero, and leave Output at 0 dB. Raise Fatness until the sound has the body you want, then add Color for brightness and bite. Match loudness with Output when comparing bypass. The software defaults are 1x oversampling, Auto Gain Off and Mix 100%; these are not a factory-preset recommendation for every source.

## Controls

| Control | Use |
| --- | --- |
| Fatness | Adds saturation and peak compression for a denser sound. |
| Color | Shapes brightness and high-frequency character. |
| Gain | Adjusts the wet processing path's gain response, from -36 to +36 dB. |
| Output | Final level after dry/wet blending, from -24 to +12 dB; factory preset changes preserve it. |
| Mix | Dry/wet blend from 0 to 100%; tap the value to open the slider. It closes about 400 ms after edits stop. |
| Auto Gain | Smoothly compensates the processed level toward the input RMS. It defaults Off and is not a limiter or loudness standard. |
| Oversampling | New instances and all factory presets use 1x. Tap the value for 1x, 2x, 4x or 8x. Selecting a row closes the popup, including the current choice. |
| Input/output meters | Stereo peaks over -60 to +6 dBFS. Reached upper cells turn red at clipping, with a 750 ms hold. |

## Mixing ideas

Use modest Fatness to add body to a lead, increase it for a more assertive bass, or blend a heavily processed drum sound with the dry signal. Back off Fatness or Mix if transients soften too much. Use the Output fader to keep the signal at the level your mix needs; a louder setting can skew a bypass comparison.

## Oversampling and CPU

Higher oversampling reduces aliasing while increasing work. All four engines are prepared ahead of time; mode changes crossfade without allocating in the audio callback. The aligned dry/wet paths share the reported 32-frame latency. Mix at zero does not bypass processing; host bypass behavior depends on the MPC. No on-device CPU percentage or Gen1 performance claim has been measured. Use lower factors for less exposed sources or many instances, and render tracks when needed.

## Installation

Requires MPC OS 3.10.1 or later with Enable Enhancements and External Plugin
Support. Download the [current release](https://github.com/freqheads/fatstack-mpc/releases),
extract it, and copy the complete `FreqHeads - VST - Fatstack` folder into
`VST2 Plugins` at the root of your USB or SD drive. Save your project before
restarting the MPC app, then select Fatstack under External Plugins.

For macOS, copy the release VST3 bundle into `~/Library/Audio/Plug-Ins/VST3/`
and rescan plugins in your DAW. The desktop interface has the four core controls;
Mix, Auto Gain, the MPC meters and oversampling controls belong to the MPC wrapper.

Version 1.1 was user-verified on MPC XL (Gen2), OS 3.11.0.12. Gen1 remains
unverified. See [release notes](../RELEASE_NOTES.md) for version-specific fixes.

## Sound

Fatstack is very close sonically to Sausage Fattener. Its matching tests cover
complete recordings, including automation and silence; the [comparison summary](RESEARCH.md)
shows the results and remaining limits. Use Output to match levels when judging
the effect in your mix.
