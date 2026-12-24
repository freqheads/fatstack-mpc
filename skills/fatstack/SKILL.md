---
name: fatstack
description: Help with FreqHeads Fatstack usage, installation, builds, development, and sonic comparison with Sausage Fattener. Use for Fatstack work, including its MPC wrapper and macOS VST3, rather than unrelated audio plugins.
---

# Fatstack

Support the user's requested usage or development task. Locate the intended
`freqheads/fatstack-mpc` checkout first; an empty chat workspace need not be the
plugin repository. Check its branch, local changes and applicable instructions.
Use existing source and version-specific evidence rather than reconstructing
the current product from an old experiment report.

## Clean up completed runs

Disk cleanup is part of completing every test, measurement and experiment.
Remove owned temporary artifacts as soon as the corresponding case or batch
finishes, including failed or interrupted attempts after saving their useful
failure evidence. Do not leave cleanup for another conversation or keep scratch
indefinitely for possible future reuse.

Before deleting scratch, save concise durable findings, including failures,
small scalar metrics/raw timing pairs needed to support claims, commands,
settings, seeds and source/input/artifact hashes. Preserve unique source changes
as maintained code or reproducible patches; reusable changes belong in DSP Lab.
Consolidate redundant logs and worker dumps instead of keeping entire scratch
trees. Reports must distinguish retained evidence from deleted temporary paths.

Use DSP Lab-owned workspaces and existing cleanup mechanisms; clean one case at
a time and use context managers or finally blocks so failures also release
files. Remove generated renders/audio, reference captures, sample arrays,
intermediates, disposable test hosts/binaries, object files, build/compiler
caches and experiment copies/worktrees once no active job needs them and unique
changes are saved. Recreate disposable artifacts from the retained recipe when
needed again. Do not add plugin-local generic cleanup infrastructure.

Delete only verified, owned scratch. Preserve Git stores, maintained source and
fixtures, user-provided originals, licensed/private source resources, active
work and explicitly retained release/rollback packages. Keep generated bulk data
only when the user requests retention or an established regression fixture
requires it; identify that reason and path. Never sweep shared temporary roots,
other agents' work, installed plugins or device files outside the existing
authorized scope. Verify cleanup actually completed and report any leftovers
and their reason instead of silently treating them as removed.

## Choose the needed guidance

Read the relevant reference, then the linked guides in that checkout:

- Controls, practical settings or installation: [usage and installation](references/usage-install.md).
- Source changes, building or testing: [development and builds](references/development-build.md).
- Matching objectives, experiments or similarity claims: [comparison objectives](references/comparison.md).

The checkout's `docs/README.md` is the human documentation entry point.
`docs/RESEARCH.md` summarizes current matching, `RELEASE_NOTES.md` summarizes
fixes, and `measurements/INDEX.md` links dated evidence and rejected ideas.
Treat archived “not installed,” “unreleased” and “unresolved” statements as
version-specific, not automatic descriptions of the current product.

## Require DSP Lab for reusable infrastructure

Use [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) for **any and all
reusable infrastructure components**. This includes shared signal/probe
primitives, host discovery/capture, process orchestration, audio I/O, temporary
workspaces, generic metrics, experiment scheduling, provenance and validation
utilities. Compose its existing APIs before writing new machinery.

Keep Fatstack's sound-specific DSP composition, named probe recipes, parameter mappings,
comparison/acceptance policies, UI, state handling and plugin-specific tests in
Fatstack. SDK/JUCE build tools remain the native compiler/packaging interfaces;
DSP Lab is the shared experiment infrastructure, not a replacement plugin SDK.

If a reusable component is missing or deficient, implement or extend it in
DSP Lab, test compatibility with affected consumers, and prepare the upstream
change rather than creating a parallel Fatstack-only infrastructure copy.
Use an approved, available shared commit when updating the consumer pin;
creating this skill does not authorize publishing or merging unrelated changes.

Install the exact pin from `requirements-dsp-lab.txt` into the interpreter
running the experiment. Read `docs/DSP_LAB.md` before changing that pin. Preserve
fixture samples/RNG order, numeric policies and historical reporting semantics
when extracting common mechanisms. Normal MPC/DAW plugin users do **not** need
to install Python or DSP Lab.

## Preserve the product contracts

- Canonical DSP is `plugins/Fatstack/src/`; the released MPC wrapper is
  `mpc-skin/plugins/Fatstack/`. Synchronize canonical changes with
  `mpc-skin/sync_core.py` and verify parity.
- The raw core owns four controls; the MPC wrapper has 17 parameters. The
  historical Wide prototype has a separate identity and schema. Preserve the
  intended component's IDs/order, state, presets and explicit Float/FMA behavior.
- Gain spans −36…+36 dB. Legacy plain-value states preserve levels within Float
  precision; historical external normalized automation outside the center
  cannot be inferred automatically. Presets preserve Output trim.
- New MPC instances and factory presets use 1× oversampling. Normal source
  builds use adaptive limiter-only processing for selected 2×/4×/8× ceilings;
  published 1.3.0 predates this integration. Legacy chunks retain their graph. Raw desktop latency is zero; MPC wrapper latency is 32 frames.
- Keep builds, functional tests, reference-sample comparisons and real-device
  validation distinct. A successful build does not establish a sound match or
  authorize installing on a device. Follow the user's actual installation scope.

## Communicate the result

It is appropriate to describe Fatstack as **very close sonically to Sausage
Fattener**. Support stronger claims with the current pinned source/artifact
and complete-record evidence; see the comparison reference. Do not turn a
heuristic proxy into a listening threshold or an experiment count into a
similarity percentage. Preserve the known failure and platform limits.

Write for a human user or developer. Explain behavior and practical fixes in
guides/release notes; keep worker journals, immutable metrics, hashes, rejected
candidates and package-validation receipts in the research archive. Update its
index when adding a study. Keep generated audio and dense arrays out of Git.

## Prefer reusable DSP building blocks

Before adding or changing runtime audio code, inspect DSP Lab's
[runtime DSP API](https://github.com/freqheads/dsp-lab/blob/e7ed8b6bdfff04e5ea280a23a2f020f4bece1d47/docs/RUNTIME_DSP.md).
Reuse a maintained block with explicit arguments for sample type, coefficients,
thresholds, interpolation, smoothing cadence/settling, arithmetic policy and
lookahead when those describe a genuine common mechanism. If a needed reusable
mechanism is missing, extend and document DSP Lab, then integrate its immutable
commit. Do not create plugin-local copies, sibling-source fallbacks or switches
on plugin names in shared code.

Keep signal-chain topology, sound-specific coefficient/transfer design, control
mappings, tables, state/presets and acceptance policy in the plugin. Distinct
algorithms can share low-level kernels without merging their behavior. Preserve
Float/double precision, explicit FMA/grouping, approximations, denormal/nonfinite
handling, update clocks, reset/warmup/tails, stereo linking and measured/reported
latency. A generic replacement with similar controls is not a neutral refactor.

For a behavior-preserving extraction, run the consumer's
`tests/runtime_reuse.py` (and its SDK argument when required) against its frozen
pre-extraction commit with the same compiler recipe. Require exact unfitted
output for the declared same-platform cohort; include automation, reset, silence,
tails, rate/block changes and opt-in profiles affected by the change. Run real
wrapper/native tests too. State remaining host, ARM/device, CPU and listening
limits; do not infer universal sound parity from one cohort.

Document each shared API's signature, units, bounds/preconditions, arithmetic,
state/reset, ownership, allocation/error behavior and latency in DSP Lab's
runtime API reference, with a runnable example and behavioral checks. Document
each consumer's settings and rationale in `docs/RUNTIME_DSP.md`. Keep shared
headers a build dependency; compiled plugins require no Python or shared runtime
installation. Follow the consumer's pinned build instructions and rebuild when
that pin changes.

Preserve numerical call boundaries when extracting inlined DSP. A standalone
kernel can match while the complete engine differs under another compiler;
compare both levels with production flags. A fixed-size shared plan can retain
the original combined algorithm boundary when smaller helper calls cannot.
