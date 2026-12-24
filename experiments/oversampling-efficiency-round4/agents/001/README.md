# Corrected baseline compiler controls

Six actual native libraries were rebuilt from copied corrected CMSIS sources: default, fixed and adaptive under contraction-off/no-fast-math, and under native compiler defaults after removing those two study switches. The unconditional fixed −0.1 dB FIR output gain remains intact.

All 24 complete stereo comparisons are word-exact against the retained same-policy control. All 24 cross-policy comparisons also happen to be word-exact on this bounded 48 kHz/37-frame cohort: quiet bass, busy transients, quiet-to-hot and silence/wake, factors 1×/8×, with host automation enabled. These comparisons include startup and tails; no fitting or trimming was applied. This is not a universal contraction-equivalence result.

Run ` /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/001/probe.py` from the repository in a fresh stage. `LOCK.json` was written before compilation/output capture and records copied source, linked object and host hashes. `result.json` retains complete commands, binary/output hashes and raw scalar scores. Controls are available at `/private/tmp/fatstack-r4-001/{off,sdkdefault}/{default,fixed,adaptive}.dylib`.

The vendor CMSIS objects were linked unchanged and their hashes are frozen. Thus the default-policy builds establish native wrapper arithmetic controls, not a rebuilt default-policy vendor stack or actual SDK ARM execution. The known 8 kHz Color, 44.1 kHz startup, fullband reference, CPU and listening limits remain open. No timing or device work was performed. The first invocation was terminated at its one-second command timeout before completing any result; the owned temporary stage was removed and the recorded fresh run completed normally.
