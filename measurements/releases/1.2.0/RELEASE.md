# Fatstack 1.2.0

Fatstack by FreqHeads adds weight, warmth and punch through stereo saturation, peak compression and tone shaping. It is very close sonically to Sausage Fattener.

- Reduce estimated decoded MPC UI image memory from **54.30 MB to 8.48 MB — an 84.4% reduction** (51.79 MiB → 8.08 MiB). Shared artwork, cropped full-resolution ring tiles and narrow meter strips preserve the full-resolution background, original meter scale and all 65 animation positions. This is an RGBA asset estimate; actual process RAM includes host overhead and buffers.
- Add crisp orange outlines showing which control the data wheel will change, with narrow Output focus and tightly fitted footer labels. Tapping Oversampling, Auto Gain or Mix labels focuses the corresponding control.
- Restore reliable knob touch handling, popup backgrounds and selected Oversampling artwork. Meter bars now release immediately after clipping while the separate red clip indication holds for 750 ms.
- Preserve sound, plugin identity, parameter IDs, seven factory presets, saved-project compatibility and 1× oversampling defaults. Shared runtime building blocks use the pinned DSP Lab implementation.

**Device verified:** the exact final SDK ZIP was installed on MPC XL (Gen2), OS 3.11.0.12, all 76 files were verified by readback, the MPC app restarted, and the user accepted the final UI on December 21, 2026. Gen1 hardware and measured CPU/RAM remain unverified. Native/sanitizer, skin, package and universal Mac functional/state checks pass; both OpenMPC CPU archives pass catalog checks with zero warnings. A fresh meter/audio regression compares 11,624,580 samples exactly. Existing sound-comparison studies remain the evidence for reference matching; no new comparison campaign is claimed.

MPC requires OS 3.10.1+ with Enable Enhancements and External Plugin Support. For manual installation, use **Fatstack-1.2.0-mpc-sdk.zip** or **Fatstack-1.2.0-mpc.zip**, extract the complete plugin folder into `VST2 Plugins`, save your project, then restart the MPC app. ARMv7 and AArch64 archives support OpenMPC installers.

The Mac download is a universal Apple Silicon/Intel VST3 for macOS 11+, locally ad-hoc signed and not notarized. The desktop-source ZIP contains corresponding plugin and pinned dependency sources and build instructions. Original plugin code is MIT; dependency licences are included.

See **VALIDATION.json** and **SHA256SUMS** for exact artifact hashes and check scope, and the [source release record](https://github.com/freqheads/fatstack-mpc/tree/fatstack-mpc-v1.2.0/measurements/releases/1.2.0) for details.
