# Worker 026: delayed gain and snapshot validity

Both compiler policies pass 524,288 unchanged-expression word checks and 262,144 revision checks, with zero failures. A supplemental reset/key-reuse/wrap probe passes 11 checks per policy. The unchanged Fatstack dynamics helpers are used from the copied corrected baseline, and the new shared header is compiled only from the actual private DSP Lab source tree.

The useful conclusion is a contract boundary: an immutable captured frame already owns its delayed gain, so it does **not** need a separate gain revision. Mutating gain under the same frame key produces 255,043 stale results in the negative control. The optional revision-key implementation handles explicitly mutable snapshots; it adds state and comparison work and is not recommended as a root-cache speed improvement.

Using current instead of delayed gain changes 255,318 words. Regrouping gain changes 44,626 words under contraction-off and 44,647 under compiler defaults. Consequently the two scalar output streams differ; that failed cross-policy equality is retained. Both same-policy primary checks pass, including 5,092 nonfinite words each. Complete cached native output must not be multiplied by gain again.

This is a standalone cache/arithmetic probe, not a full-wrapper or root Core-cache test. No cache-hit rate, CPU, target, listening, packaging or fidelity claim follows. Known rate/Color/reference failures remain open. The first source lock and run remain unchanged; RESET-LOCK.json freezes the supplemental reset-key witness before its output.

Run the two commands in result.json from the repository root with the pinned interpreter. The maintained DSP Lab compare_programs helper owns disposable compile workspaces; no audio or dense arrays are retained. The private source tree remains at /private/tmp/fatstack-r4-026/dsp-lab; dsp-lab.patch recreates the added API and contract. No jobs remain.
