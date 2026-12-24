# Worker 082: executable shared API audit

The eight selected API headers compile as standalone first includes. Independent
numeric checks pass: 248,099 assertions per normal/sanitized example run, 37,688
sparse convolution outputs, 7,896 declared-delay composition outputs, and zero
observed ordinary C++ allocations during configured processing, reset and
matching signal copies. The existing 81-frame window oracle adds 300,000 checks
across 100,000 frames and 58 resets. A deliberately wrong emission-phase
expectation aborts as required. All eight audited headers are byte-identical to
the final coherent DSP Lab package source.

The independent sparse oracle covers factors 1/2/3/4/8/11, 1/3/17/67 taps,
coefficient ownership, empty phases, rings, output-reference preservation,
reset, chronology-preserving copies and unchanged destination counters.
Composition uses a declared two-base-frame delta delay with exactly matching
zero-insertion U, high-rate D and base-rate G; it checks hot residuals, completed
batches, direct factor-2 fallback, reset, copies and batch errors. This checks
API mechanics and analytically specified phase/delay without borrowing another
sparse implementation as its oracle. Exactly representable dyadic data avoids
confusing accumulation-order differences with indexing errors.

Retained limitations are concrete: shortcut eligibility hard-codes `f_ != 2`;
prepared capacity hard-codes 64 with no reserve API; current documents disagree
on whether zero-sized prepared batches are accepted (they are). G must match
the caller's interpolation/D linear response; configure does not verify it.
An additive private DSP Lab patch supplies a runnable example and a full
contract supplement. It changes no arithmetic, policy, package, production,
shared checkout, compiler or consumer source.

Run from the consumer repository:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/082/run.py
```

The retained private DSP Lab stage is `/private/tmp/fatstack-r3-082/dsp-lab`.
`run.py` records every compiler/execute argv, diagnostics, expected failure,
source/input/binary and shared-object hashes in `result.json`. The source is
also retained as `runtime_sparse_contract.cpp`; `shared-api-example.patch`
adds that example and its documentation to DSP Lab without production changes.
The shared f32 CMSIS objects come from the frozen earlier local build; they
are linked rather than rebuilt. No package build duplicates workers 081/083.

Sanitizers instrument the example and C++ headers, **not the precompiled CMSIS
objects**. Allocation interception observes ordinary new/new[], not arbitrary
malloc or over-aligned allocation. These generic results do not qualify the
complete consumer, arbitrary floating-point bit equality, fidelity, CPU,
hearing, ARM/device execution or product latency. No timing or music was used.
