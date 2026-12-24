# Worker 085: final compiled-out preservation audit

The six actual compiled default libraries (guardband, permit045, balanced,
sparse050, contiguous, balanced_contiguous) match the retained released library
word-for-word in the bounded lifecycle cohort. Four additional defaults built
against installed private wheels also match release directly. There are 128
comparisons, 4,194,304 compared float words, zero unequal words, and finite outputs
throughout. No timing was performed.

The comparisons use the existing actual ABI contracts host. Each load enforces
17 parameters, seven programs and 32-frame latency. Initial sample rates are
44.1 and 48 kHz for the six source-build libraries, and 48 kHz for the four
wheel-build libraries; initial callbacks are 37 and 511 frames, with all four
initial factor choices. The host applies factor/control automation, nonfinite
inputs, silence, rate changes, a change to 1024-frame callbacks, saved-state
reload, and final silence without fitting, trimming or normalization.

All six complete schema/factory constructor blocks match retained release
source exactly, including the ordered 17 IDs, ranges, defaults and factory
program values. All 67 package-visible skin, Content and plugin.json files
match retained release hashes. Private candidates stage source rather than
their own UI assets, so resource equality is specifically production-to-release
lineage, not a claim about separately assembled candidate packages.

Fresh compiler preprocessing under each recorded default build command removes
the island/common-core call sites and retains the fixed default state policy.
The recorded commands have no FATSTACK_LIMITER_ISLAND define. Binary receipt
hashes are checked wherever the source report supplies them, and all wheel
default hashes match their package build receipts. Source, shared include trees,
linked CMSIS objects, package artifacts, inputs and host/recipe identities are
retained in hashes.json. Source receipt roles are explicit: the guardband,
balanced and balanced_contiguous reports' `source` key refers to
LimiterIsland.h, as shown by their producing recipes; it does not refer to
Fatstack.cpp. The initial provisional mismatches from misreading that label
were corrected before the final complete rerun. A first command attempt with
a one-second timeout was stopped during preprocessing; none of its partial
records enter the final result.

Run from the repository with:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/085/run.py
```

result.json contains all scalar and per-case results, lineage, full failures
(empty), and limitations. commands.json retains executed compiler/host argv;
hashes.json retains artifact identities. Preprocessed sources and nonmusical
numeric input buffers remain disposable under /private/tmp/fatstack-r3-085.

This reuses actual compiled defaults instead of rebuilding them. It does not
prove arbitrary-input equality, runtime parameter-ID introspection, saved chunk
byte equality, hardware/listening acceptance, or enabled-adaptation quality.
FSAC-aware state framing remains different from release. Guardband and permit045
have no final installed-wheel-built default in this audit. Retained adaptive
partition/fidelity failures remain outside this preservation result.
