# Fatstack 1.0.0

Fatstack by FreqHeads adds weight, warmth and punch through stereo saturation and peak compression. Shape the sound with Gain, Fatness and Color, then use Mix, Auto Gain and Output to balance it.

- New instances and all seven factory presets select 1× oversampling. Optional 2×, 4× and 8× modes remain available.
- Smaller 65-frame UI filmstrips keep every texture below 16384 pixels while preserving the MPC page layout and touch targets.
- Gain spans −36…+36 dB, with the Gain–Fatness–Color control order and corrected normalized mapping.
- Saved projects retain explicit oversampling settings; factory presets preserve Output trim. Parameter IDs and plugin identity remain stable.

Requires MPC OS 3.10.1+ with External Plugin Support. Original code is MIT licensed; third-party notices are included. ARMv7 and AArch64 catalog archives pass with zero warnings. Native and sanitizer checks cover presets, popups, meters, idle recovery and DSP parity.

**Gen2 verified:** user-tested on MPC XL, OS 3.11.0.12, December 18, 2026. UI fit, 1× defaults, audio/controls, all presets, popups, Q-Links and project save/reload passed. Gen1 is unverified.

Existing normalized Gain automation from the earlier narrower range changes behavior away from the center; saved plain-value Gain settings preserve their level within Float precision. Fatstack remains an approximate independent response model, with no sample-identity or inaudibility claim.

Downloads: `Fatstack-1.0.0-mpc.zip` is the original SDK folder for manual copying or the official SDK installer. OpenMPC uses the per-CPU `armv7` / `aarch64` archives; `mpc-sdk` is the converted universal alternative. See SHA256SUMS and VALIDATION.json.
