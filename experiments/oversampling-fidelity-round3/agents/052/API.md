# Combined FIR signal history contract (private proposal)

Objective: preserve native CMSIS signal continuation while making reset, copy,
exact import, bounded priming and zero-history metadata coherent. This replaces
sequential application of round-two 056/065 patches. It intentionally defers
056's forced-positive-zero arithmetic shortcut. No FIR output arithmetic is
elided; the certificate is information only. Signed-zero bits remain in imported
history and ordinary CMSIS processing decides output bits and exception behavior.

`CmsisFirF32::projectSignalHistory(const float*, size_t)` requires exactly
`signalHistorySize()` chronological samples, oldest first, where size is taps-1.
`primeHistory(const float*, size_t)` takes any caller-owned readable chronological
span, retains the last taps-1 samples and left pads any missing samples with +0.
Both clear scratch, allocate nothing, perform no filter calculations, and return
false before mutation for unconfigured or null-positive-count input. A null
zero-count prime resets signal history; exact import accepts null only for a
one-tap configured kernel. Input spans must not alias owned storage. Lifetime is
limited to the call; no pointer is retained. Count is input samples, including
when decimating; next processing begins at the ordinary phase-zero boundary.
Neither API infers nonlinear history or coefficients from another factor.

`zeroHistoryKnown()` is false when unconfigured, true after configure/reset and
true precisely when all retained taps-1 signal-history samples compare equal to
zero. Signed zeros count as zero; nonfinite samples count as nonzero until they
leave the retained support. This is not a claim that output must be positive
zero or that arbitrary arithmetic can be skipped. `finiteCoefficients()` reports
coefficient finiteness; it does not authorize elision. Empty history is vacuously
zero. All valid processing updates the certificate from input before processing;
rejected calls leave state and metadata unchanged. Reset canonicalizes owned
storage to +0 without touching coefficient configuration or counters.

`canCopySignalStateFrom(const CmsisFirF32&)` checks both configured kernels,
coefficient bits, stride, maximum block and state size. Copy transfers signal
storage and zero-history metadata, retaining destination pointers and ownership.
Mismatch returns false without mutation; self copy is allowed. No allocations.
Configure/reserve remain setup operations that may allocate. Physical diagnostic
counters are global, non-atomic and outside signal state; reset does not reset
them. No concurrent calls on an object; diagnostics require external serial use.

The polyphase template preflights ALL phases before copying any state, fixing
partial mutation when a later phase differs. Its kernel contract now includes
`canCopySignalStateFrom`; both staged scalar and CMSIS kernels supply it.
Polyphase exact import requires enough common base-history samples for every
phase, each of which takes its own suffix. Bounded prime permits short input and
pads each phase. These optional member APIs require history-capable kernels.
Zero-length empty histories avoid null pointer arithmetic. The scalar kernel
only gains copy preflight; no new scalar history API is claimed.

All methods preserve coefficients, stride and declared latency. They do not
validate caller epochs, control histories or arbitrary decimation phase. Actual
native ARM64 NEON CMSIS kernels were exercised with `-O3 -ffp-contract=off`.
Other CMSIS state layouts and production contraction policies remain unqualified.
The retained FATSTACK Path fixture reconstructs destination-factor nonlinear
history; it is not a full-wrapper transition, scheduling or hardware test.

Example: configure equal kernels a and b, process a prefix through a, then call
b.primeHistory(prefix, prefixCount). Their common future suffix should match at
the phase-zero boundary. contracts.cpp exercises this, reset/copy/import order,
coefficient mismatch, invalid dimensions/null calls, signed zeros, NaN history,
finite-coefficient flags, zero metadata and allocation-free composed calls.
run.py rebuilds the contracts and retained actual Path continuation probe.
