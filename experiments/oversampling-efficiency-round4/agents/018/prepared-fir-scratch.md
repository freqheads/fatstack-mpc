# Prepared FIR scratch proposal

`PreparedFirScratch<Channels>::prepare(maximum, expansion)` owns planar Float32
input and high-rate temporary storage. Dimensions are positive frame counts and
an integer expansion factor; invalid/overflow dimensions throw invalid_argument.
Preparation allocates and can throw allocation exceptions; call off audio thread.
`accepts(count, expansion)` validates active prefix dimensions, including zero.
`input(channel)` and `high(channel)` return nonowning pointers valid until next
prepare or object destruction; channel must be below Channels. No process-time
allocation, clearing, arithmetic, history, reset, or latency is introduced.

Caller must validate first, overwrite every active input element, and write every
active high-rate output before any read. Only count*expansion high-rate words are
valid; stale capacity suffixes may never be consumed. Reset is the FIR kernel's
responsibility; scratch needs no reset if the overwrite contract holds. Scratch
must not be concurrently shared or aliased with a kernel's persistent state.

Example: prepare(64,4); if accepts(n,4), pack n input words, upsample into high,
process exactly n*4 high words, and decimate exactly n*4 words. Never substitute
capacity for count. This proposal moves temporary arrays from render stack to
instance heap; it adds per-instance storage and promises no CPU improvement.
