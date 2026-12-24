# 128x reference extension (worker005)

Run `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/005/reference.py` from the repository. Private stages and libraries stay in `/private/tmp/fatstack-swarm-005`. This is an extension/replication of worker001, not an independent implementation of the plugin reference.

All six 64x/128x whole-record comparisons pass the unchanged engineering screen, including startup; no fitting, normalization or sample removal. Worst RMS is -88.52 dBFS, peak -50.76 dBFS. All six 1x outputs remain exactly equal to existing island1x. This does not erase worker001's 32x/64x peak failures.

The independent constant-knee analytic diagnostic records whole8192-frame64x/128x comparison separately from its secondary4096-frame coherent steady window. Nonfundamental RMS plateaus at roughly -115.11 dBFS, while error against the unfiltered analytic fundamental plateaus near -88.04 dBFS. The common finite-support FIR/filter/float transfer bias therefore remains despite factor convergence. This is a limited reference candidate, not a universal fidelity or perceptual oracle.

Only the staged path maximum changes to128 and scratch to8192 doubles (64*128), safely within the CMSIS8-bit factor domain. No production edits, CPU measurements, listening, actual MPC execution or device actions.
