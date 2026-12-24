# Worker 086: bounded offline target build receipts

All six frozen BALANCED and balanced_contiguous native default/fixed/adaptive
commands compile and link freshly. These are macOS ARM64 study binaries with
`-ffp-contract=off -fno-fast-math`, not MPC execution.

Both adaptive candidates also compile and strictly link (`--no-undefined`) as
ARM32 Linux hard-float Cortex-A17 and ARM64 Linux Cortex-A55 ELF shared libraries.
Those four follow-up builds use the SDK's default contraction policy (no explicit
contraction override), including freshly compiled cached CMSIS F32/F64 FIR
objects. The SDK builder uses O2 without explicitly setting contraction; do not
silently equate these target builds with the study's contraction-off results.
No compiler flags or source in production, the SDK, or DSP Lab were changed.

The initial four strict links deliberately lacked cross-target CMSIS dependencies
and failed with unresolved FIR symbols. Those complete failures remain in
result.json. Compiling all eight FIR C objects for each target resolves them;
all four follow-up links pass. No downloads or network were used.

Static disassembly confirms NEON floating-point vector operations and fused
instructions in the complete libraries. Counts include the whole linked binary,
including runtime/library code, and establish neither dynamic coverage nor the
arithmetic of any particular processing path. ARM32 requires the selected hard
float / NEON-VFPv4 target. ARM64 uses the selected Cortex-A55 target. The ELF
DT_NEEDED lists contain libc, libm, libpthread and libdl; ARM32 additionally lists
ld-linux-armhf.so.3. The target triples cap glibc at 2.31, but installation and
hardware dynamic loading have not been tested.

Commands, return codes, full initial failures, source/shared/binary hashes and
scalar build counts are in result.json. Disassembly, dependency reports and
binaries stay under `/private/tmp/fatstack-r3-086`; none are intended for Git.

Reproduce sequentially from this directory using the installed study Python:

```
/private/tmp/fatstack-1.3-release-venv/bin/python run.py
/private/tmp/fatstack-1.3-release-venv/bin/python complete_cross.py
/private/tmp/fatstack-1.3-release-venv/bin/python inspect.py
```

This is compilation/linking evidence only. There are no signal inputs, audio
probes, CPU timings, cross-platform numerical comparisons, listening results or
MPC execution. The cross-target default and fixed variants were not built; only
the four adaptive target combinations were bounded into this task.
