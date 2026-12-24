# Worker 072 — ARM link evidence and runtime scope

Read the FATSTACK and DSP Lab skills; this bounded static audit adds no reusable runtime or infrastructure implementation. Inspected four surviving round-three adaptive ELF libraries: balanced CMSIS and balanced contiguous, each ARM32/ARM64. All current file hashes, raw ELF header values, exact commands, dependencies, symbol records and prior compile/link recipes are in `result.json`. Full fresh header/symbol outputs are under `/private/tmp/fatstack-r4-072`.

Two ELF32/ARM (machine 40) and two ELF64/AArch64 (183) shared libraries survive. Each defines all eight CMSIS FIR symbols and has zero undefined CMSIS FIR symbols. ARM32 still imports 69 dynamic symbols, ARM64 85; libc/libm/pthread/dl dependencies remain, with ld-linux-armhf.so.3 additionally required on ARM32. Strict historical linking therefore does not establish loader availability on the MPC.

The eight retained historical successful compile/link commands use Cortex-A17 hard-float and Cortex-A55 Linux targets, glibc 2.31, O2 and SDK-default contraction. They are provenance, not newly executed builds. Native signal-study recipes explicitly disabled contraction/fast math; current ELF identification does not establish numerical parity across those policies. These are prior adaptive artifacts, not fresh round-four candidates or target fixed/default controls.

Negative controls reject a genuine ARM32 file presented as ARM64 and a copied library with corrupted ELF magic. `file` returns status zero for the corrupted file while identifying it as data; llvm-objdump rejects it with status one. A successful `file` command alone is insufficient validation.

No actual MPC execution evidence occurs in the inspected round-three README/worker086 receipt; both explicitly disclaim target execution. No MPC loading, audio, CPU, deadline, listening or device qualification is established here. Readelf was unavailable; Apple llvm-objdump and raw headers were used. One broad initial tool search timed out and hit an unrelated unreadable temp directory; the concrete audit was bounded to known paths and completed successfully.

Reproduce from the repository root:

```sh
python3 experiments/oversampling-efficiency-round4/agents/072/probe.py
```

Only `agents/072` and fresh `/private/tmp/fatstack-r4-072` were written. No jobs remain.
