# Worker 040: antiphase transport rejected

Implemented an experimental DSP Lab `copyNegatedSignalStateFrom` operation for the actual private CMSIS Float32 FIR and polyphase wrapper. The reproducible patch includes API, allocation/reset, compatibility, error and latency contracts. The private tree is `/private/tmp/fatstack-r4-040/dsp-lab`; production/shared sources were not edited.

The native probe links the existing pinned CMSIS NEON objects and uses corrected-baseline guardband coefficients, actual Hermite block clipping and scalar LUT ramp clipping. Eighteen cases cover 2×/4×/8×, 1/37/64-frame chunks, startup, silence/tails, reset, signed zero, infinity/NaN, and separate postgain versus an intentionally incorrect shared-gain control. Each case retains all 1,224 frames in its mismatch counts; arrays are temporary stack memory.

**Reject unconditional antiphase output sharing under the exact bitwise contract.** At all factors the ordinary finite case has 199 word mismatches, all zero-sign differences. At frame zero the sign-shared candidate produces `0x80000000` while independently processed right produces `0x00000000`. The signed-zero case fails all 1,224 output words. Nonfinite cases retain 200 word failures; the direct clip witness also demonstrates NaN sanitization is not sign-equivariant. Finite nonzero samples showed no numeric mismatch in this bounded cohort. No tolerance was relaxed and zero signs were not canonicalized.

Negated state continuation matched the independently processed right state at all 18 × 36 checkpoints, each using a divergent seven-frame continuation. That bounded success does not repair output-word failure or establish full state byte equality. The unequal-gain negative control produces 1,025 numeric mismatches per factor, showing why postgain must remain independently applied per channel after shared transport. No fixed FIR gain expression was moved, fused, made conditional or changed: this isolated probe ends at FIR output and tests the separate caller gain boundary; it does not implement the complete wrapper's fixed −0.1 dB postgain.

Reproduce from repo root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/040/run.py
```

`LOCK.json` freezes commands, inputs and source/object hashes before execution. `result.json` and `scalars.jsonl` retain scalar results and hashes. The first compile failed because this environment omits the libc++ include path; `LOCK-attempt1.json` and `build-attempt1.txt` retain that failure. The successful recipe explicitly includes the installed macOS SDK libc++ headers, with contraction off/no fast math. No SDK-default rebuild, full-plugin render, CPU timing, hardware run, listening claim or production promotion was performed. No jobs remain.
