# Final eight dependency and mutation audit

All eight candidates were scanned under their recorded default, fixed and
adaptive native compiler flags: 24 successful `-M -H` preprocessing passes,
1,066 distinct active dependency paths. `dependencies.json` retains each
translation unit, compiler-observed include edges, dependency role, file hash,
linked object hash and binary hash. This is a current dependency snapshot,
not proof of historical source-to-executed-binary identity.

For guardband, balanced and balanced_contiguous, the recipe's `hashes.source`
is LimiterIsland.h, not Fatstack.cpp (nine mode records). Such a receipt alone
cannot detect a translation-unit change. Other headers and linked CMSIS objects
also require their own dependencies; a single source hash is insufficient.

Sixteen negative controls copied plugin sources into this worker's temporary
directory and inserted an explicit preprocessing error into Fatstack.cpp or
LimiterIsland.h, once each per adaptive candidate. All 16 changed their source
hash and were rejected by the compiler. Original source and binaries were not
mutated. These controls prove sensitivity of the fresh dependency/compiler
check, not sensitivity of historical execution records or preservation of DSP
behavior. No audio input or DSP execution was needed.

CMSIS object recipes identify two different source roots: Float64 uses the
study checkout; Float32 uses `/private/tmp/fatstack-r2-cmsis`. Resolving each
recipe's actual C source root yields zero source-receipt mismatches and zero
object-receipt mismatches. Four Float32 C files are absent from the study
checkout; that is not a mismatch against the actual build recipe. Native C++
include graphs use the checkout headers selected by their recorded flags;
this does not prove all historical CMSIS C compilation dependencies.

The active native C++ SDK, libc++ and compiler/system include files are hashed.
Their historical contents, compiler/linker executable identity at the original
build, implicit runtime/startup objects, runtime dylibs and OS environment are
not fully closed. Current hashes cannot retroactively establish execution
provenance. This worker neither rebuilt nor ran the binaries. ARM compilation
is not ARM execution. Worker 097 must freeze later identities; this audit is
not that lock.

Worker 083 owns package inventory/negative-header evidence and 086 owns target
build evidence. The coordinator's additive `post-builds.json` is hashed and
referenced: it records 64 exact native installed-wheel cases and four corrected
ARM32/64 strict links. Those records were not independently rerun here and do
not remove target-runtime or historical provenance gaps.

Run with:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/094/run.py
```

The first launch used an insufficient one-second outer timeout and was safely
rerun to completion. No timings, Git operations, network, device actions,
production changes or shared source mutations were performed.
