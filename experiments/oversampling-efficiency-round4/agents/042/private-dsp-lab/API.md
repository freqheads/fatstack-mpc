# Private DSP Lab proposal: binary32 witness classification

`runtime_witness_classes.hpp` is an additive, unintegrated header in
`dsp_lab::runtime`. It accepts IEEE binary32 samples by const reference and uses
memcpy into uint32_t, then integer masks/order. It neither executes floating-point
comparisons nor modifies samples or FP control registers. All calls are bounded,
allocation-free, stateless, noexcept, zero-latency and have no reset requirement.
The caller owns all references and policy snapshots, and must serialize any
external FP-environment changes. There is no retained pointer or shared state.

`witnessClass(x)` distinguishes positive zero, negative zero, subnormal, normal,
infinity and NaN (including signaling encodings without evaluating the NaN).
`witnessEnvironment()` snapshots ARM64 FPCR or x86 SSE MXCSR control bits, omitting
sticky status bits on x86. Unsupported architectures return known=false. x86
MXCSR bit15 is FTZ and bit6 is DAZ; ARM64 FPCR bit24 is FZ. ARM64 FZ is not claimed
to provide separately selectable x86 FTZ and DAZ behavior. This does not cover x87,
software emulation, compiler assumptions or all target exception behavior.

`WitnessPolicy{environment, arithmetic}` declares separate-arithmetic or SDK-default
compilation; the caller must supply truthful build metadata. Tokens are necessary
preconditions, not proofs of equivalent compiled code. FP environment is per
thread; snapshot/check must occur on the actual processing thread and at relevant
boundaries. Cross-thread snapshots are insufficient. Caller must not change the
environment between checking and using a witness.

`witnessInputCandidate(x, positiveNormalBound, captured, current)` rejects unknown
or changed environments/policies and invalid bounds. It returns false for every
subnormal, negative zero, infinity and NaN regardless of FTZ/DAZ/FZ. Positive zero
or a finite normal magnitude <= positive finite normal bound returns true. Units
are caller-provided linear magnitude; there are no implicit threshold choices.
False mandates the original processing path. True is only an input classification
and cannot authorize bypassing FIR, downstream state, tail, gain or output work.
The positive-zero/negative-zero asymmetry is deliberately conservative; the
consumer may depend on a zero sign. No denormal flushing is introduced.

Example: capture policy on processing thread, retain original sample bytes, call
`witnessInputCandidate(input, bound, captured, current)`; fallback on false and
apply independent full-state/response conditions on true. Build and run the
adjacent `probe.cpp` using commands in `result.json`.

Integration would require ordinary DSP Lab packaging/API review and actual
consumer same-policy tests. This proposal does not alter runtime.hpp, installed
packages, production code, plugin control mappings or dependency pins. No
full-plugin sample preservation, CPU saving, target parity or audibility claim.
