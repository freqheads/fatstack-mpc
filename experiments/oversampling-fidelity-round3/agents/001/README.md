# Selected shared Float32 proposal consolidation

The selected uniform candidate now has one private DSP Lab source tree at
`/private/tmp/fatstack-r3-001/dsp-lab`. Its standalone headers, API guide,
contracts and optional CMSIS build helper are consolidated into one baseline
relative patch. No shared checkout, consumer pin or production file was changed.

Seven generic contract executables and five standalone header checks pass.
The uniform-region contract also passes ASAN/UBSAN: 1,260 records, 3,355,446
threshold groups and 13,543,584 Float words match the prior evaluator. The
10-million-point curve check retains exact scalar reduced-tanh agreement and
observed original-curve error of 1.788139e-7; this is not a universal bound.
The actual wrapper dependency scan resolves ten DSP Lab headers inside this
one private tree with no sibling fallback.

The scalar FirF32 state-copy method now matches the generic polyphase/CMSIS
interface. Unconfigured scalar copies reject before accessing null storage;
coefficient/capacity/stride mismatches reject before changing state. Contracts
cover four scalar strides and a scalar polyphase copy. Existing CMSIS copy
contracts remain passing. No audio-path arithmetic was changed by this method.

The actual offline wheel/sdist command fails because this environment lacks
`setuptools.build_meta` (and wheel tooling is absent). Therefore include and
source closure are established, while built-package/full-suite/published-pin
qualification remain open. The conflicting prior zero-tail and history-prime
extensions are explicitly excluded; this work does not claim to resolve their
combined API.

[Result and exact commands](result.json) · [Consolidated patch](dsp-lab.patch)

There is no full-wrapper render, CPU, actual MPC or listening claim. CMSIS
objects are reused and hashed; the sanitizer run covers standalone nonlinear
contracts, not vendor objects.
