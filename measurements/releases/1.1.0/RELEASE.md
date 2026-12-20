# Fatstack 1.1

Fatstack by FreqHeads adds weight, warmth and punch with stereo saturation, peak compression and tone shaping.

Version 1.1 refines Color, Gain, control smoothing, silence/wake transitions and host lifecycle behavior. It preserves the approved interface, stable plugin/parameter IDs, seven factory presets, 1× defaults, optional oversampling, Mix, Auto Gain and Output trim.

The 100-agent comparison study achieved sample-exact output on 285 native recordings and 81 final Mac VST3 recordings. These panels overlap and do not prove universal identity. The rebuilt 1.1.0 universal Mac plugin is rechecked on 21 complete reference recordings with zero unequal samples; both Apple Silicon and Intel functional/state checks pass. A 384 kHz stress recording still differs because the original reference produces NaNs while FATSTACK remains finite. Raw Mac VST3 latency is zero; the MPC wrapper separately declares 32 frames.

MPC requires OS 3.10.1+ with Enable Enhancements and External Plugin Support. **Gen2 verified:** user-tested on MPC XL, OS 3.11.0.12, 2026-12-18. Audio/controls, 1× defaults, presets, popups, Q-Links, meters after silence and project save/reload passed. Gen1 hardware is unverified. See VALIDATION.json, SHA256SUMS and the source release record for exact build/test scope.

MPC downloads include ARMv7 and AArch64 OpenMPC archives, the original SDK ZIP and a converted universal SDK ZIP. The Mac VST3 download is locally ad-hoc signed. Original MPC code is MIT licensed; all applicable third-party notices accompany the downloads.
