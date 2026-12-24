#004: Off direct output sink

Implemented a private DSP Lab nonowning planar output view and Fatstack topology adapter. At selected1x the island writes directly into prepared wrapper outputs; its final buffer copy is suppressed. All history and clipping arithmetic remain, preserving future warm history. Real FIR output postgain is untouched. This removes2N Float copy assignments per callback; no timing or CPU improvement is claimed.

128/128 complete stereo records are word-exact to worker001 rebuilt same-policy corrected controls: four original workloads ×8/44.1/48/96kHz ×1/37/128/511frames ×contraction-off/default wrapper arithmetic, selected1x, automation enabled. Includes fixture startup, silence/wakes and tails with no fit, trimming or normalization. Scalar results/output hashes retained; temporary capture arrays were managed by the existing shared render adapter. Full fixture inputs were not shortened.

Run `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/004/probe.py` after removing only its owned private stage. The LOCK predates captures. `plugin-topology.patch` and `private-dsp-lab/proposal.patch` reconstruct changes from correctedCMSIS. Both native libraries remain in `/private/tmp/fatstack-r4-004/{off,sdkdefault}.dylib`. Contract documents capacity/lifetime/no-allocation policies.

Live selected-ceiling changes are not covered; keep a transition regression before integration. This is a narrow copy-elimination proposal, not full Off overhead removal or fidelity improvement. Vendor objects are unchanged; SDK-default wrapper compilation is not target runtime qualification. No production/shared changes or clocks. No jobs remain.
