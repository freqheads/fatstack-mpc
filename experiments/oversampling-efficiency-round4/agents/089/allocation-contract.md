# FIR f32 allocation-failure contract audit

This contract clarification describes the experimental headers in this private tree,
not a promoted runtime API or a complete consumer qualification.

`CmsisFirF32::configure(coefficients, maximum, stride)` is non-audio setup.
It validates dimensions before mutation but currently **does not provide the
strong exception guarantee** for allocation failures. In particular, same-length
coefficient storage can change before larger state allocation throws. Do not
continue using the prior configuration after failed configure. Construct and
fully configure a separate object, then move it into the live owner only after
success; caller serializes this handover outside processing. Other allocation
failure points may leave internal kernel pointers unsuitable for processing;
this audit deliberately did not invoke those unsafe continuations.

`reserve(maximum)` performs no work for capacity <= current maximum (including
zero); tested failed growth retained prior state and capacity. This is a bounded
witness, not a claim about every allocator/toolchain. `process` rejects
unconfigured, over-capacity, nondivisible stride and nonzero null-buffer calls.
Configured zero-count accepts null pointers and performs no work. Legal buffers
must cover count input and count/stride output floats; integer sizes are frames.
No process call allocates in the tested cohort. Reset clears retained histories.
Configured FIR latency/response remains coefficient-defined; none is added by
validation. Coefficient/storage ownership stays with the kernel, buffers with caller.

`PreparedCeilingBank::prepareThrough` is explicitly incremental: earlier new
paths remain when a later builder returns null or throws. Existing selected path
and its signal state remain usable. Setup is outside audio; selection/get/reset
are nonallocating under the Path contract. Concurrent setup/process is forbidden.

Runnable bounded audit: consumer
`experiments/oversampling-efficiency-round4/agents/089/run.py`, requiring the
frozen CMSIS object files and include tree listed in its LOCK.json. It performs
202 assertions per compiler policy with address/undefined sanitizers on the
C++ probe and headers. External CMSIS object files were not instrumented.
