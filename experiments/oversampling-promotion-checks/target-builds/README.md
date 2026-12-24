# Fresh target compile/link checks

The current support-policy adaptive and fixed-control variants freshly compile
and strictly link on both ARM32 Cortex-A 17 and ARM64 Cortex-A 55 Linux targets.
All eight compile/link commands pass. They use SDK-default contraction and O 2,
the installed private wheel headers and eight target CMSIS objects per
architecture. Source, header, toolchain and existing vendor-object hashes are
frozen before compiling and checked again afterward.

The vendor objects are reused from the retained earlier target build; they are
not freshly compiled here. ARM32 backend 2 is an experimental study policy, not
the released non-CMSIS ARM32 default. These are standalone ELF artifacts, not
packaged/installed plugins. No hardware execution, CPU or numerical parity is
inferred from linking.

[Plan](PLAN.json), [runner](run.py), [commands/artifact hashes](result.json).
Binaries remain in the owned temporary stage and are not committed.
