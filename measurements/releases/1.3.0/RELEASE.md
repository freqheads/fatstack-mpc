# Fatstack 1.3


- Restore selected-parameter outlines through each control's native focused
  background, preserving the orange border pixels, narrow Output outline and
  footer label fit.
- Draw the oversampling arrow in its popup button and the selected-row highlight
  in its close target, so interactive widgets paint their own indicators.
- Keep the existing audio, parameter IDs, Q-Links and touch bounds. Estimated
  decoded UI image storage is 9.19 MB versus 8.48 MB in 1.2.0, using shared,
  native-size focus backgrounds.

- Enable the CMSIS-DSP f64 FIR backend for ARM64 MPC oversampling, retaining
  the existing backend on ARM32. The measured MPC XL standalone benchmark used
  21.8–24.4% less processing time at 2×–8×; this is not an MPC app CPU-meter
  result. The default remains 1×, which bypasses this FIR work.
- Preserve the sound, parameter IDs, presets, saved-project choices and latency.
  The actual native release build matched the frozen comparison cohort exactly:
  160 cases and 3,932,160 Float words, with zero unequal words.
- Update the product description to explain the musical uses of Fatness, Color,
  Mix and level matching. Changes and validation remain in these release notes.

The UI fixes were user-verified on MPC XL, OS 3.11.0.12, in the preceding
1.2-version CMSIS candidate. The diagnostic badge is absent from 1.3.0.
The exact 1.3.0 package has no new device acceptance; ARM32 hardware remains unverified.
Native SDK host checks and universal Mac VST3 validation pass. The benchmark
and finite comparison cohorts do not establish universal sound equality or
loaded-project CPU savings. [Release validation](measurements/releases/1.3.0/README.md).

## Installation

MPC requires OS 3.10.1+ and External Plugin Support. Unzip the SDK archive and
copy the complete `FreqHeads - VST - Fatstack` folder into your drive's
`VST2 Plugins` folder. Save your project and restart the MPC app. The `-mpc.zip`
archive is identical to the SDK archive. Per-CPU packages include OpenMPC
install/uninstall scripts requiring root access on a suitably configured unit:
armv7 for Gen1, aarch64 for Gen2.

Mac: unzip the universal VST3 into `~/Library/Audio/Plug-Ins/VST3/` and rescan
your DAW. macOS 11+, Apple Silicon or Intel. Ad-hoc signed, not notarized.
The desktop-source ZIP includes pinned JUCE, SDK and DSP Lab sources/licences.
Verify downloads against SHA256SUMS. Published without a new exact-candidate device check; prior device evidence is scoped above.
