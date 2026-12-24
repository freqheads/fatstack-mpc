# Reconstructing the experimental source

These plaintext deltas preserve the measured code after temporary build stages are removed. They are research snapshots, not a proposed production upgrade. Check `manifest.json` base hashes before applying anything.

Use an isolated copy of DSP Lab at the recorded public pin. Apply `dsp-lab-from-public-pin.patch` from its root, then copy the retained proposal docs and runnable examples into that tree. Build a private wheel and verify the resulting header hashes. The optional captured-stderr Python transport has its own separate patch; it is not part of runtime-header wheel qualification.

For the Fatstack wrapper, copy the main commit's `mpc-skin/plugins/Fatstack/src` into an isolated `src` directory. Apply `fatstack-long-from-main.patch` from that stage root. A second isolated copy plus `fatstack-support-from-long.patch` reconstructs the support-derived eligibility version. Verify every target hash.

The recorded compiler commands specify the macros, SDK, CMSIS include paths and eight vendor objects. Those binaries are not bundled. Rebuild prerequisite objects from the recorded source pins/recipes and use explicit new paths; do not silently fall back to another SDK, wheel or object set. The main source tree, SDK and shared DSP Lab checkout were not modified by this study.

All output metrics, source/binary identities and failure limits remain in the study reports. Rebuilding source is separate from reproducing numerical evidence, CPU timings, target execution or listening acceptance.
