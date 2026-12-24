# Private DSP Lab bounded FIR history API

`bool CmsisFirF32::primeHistory(const float* chronological, size_t count) noexcept`
loads the latest `numTaps-1` samples (oldest first) into already owned CMSIS
state, left padding with zero if fewer samples are supplied. Older samples are
ignored. Configure first. Count is in input samples, including for decimators;
subsequent processing starts at the existing API's phase-zero block boundary.
This is not an arbitrary stream-phase restoration API. Null with zero count
resets; null with positive count and unconfigured calls return false unchanged.
Input must not overlap owned state. No allocations, coefficient/pointer ownership
changes, exceptions or filter arithmetic; state storage is cleared then copied.
Nonfinite bit patterns are copied as supplied. Latency and coefficients remain
unchanged. No concurrent use. The polyphase overload primes every phase using
the same base-rate history and inherits kernel requirements.

Example: configure two equal kernels, run a finite prefix through `a`, call
`b.primeHistory(prefix, prefixCount)`, then compare their outputs on a common
future suffix. `contracts.cpp` performs 60 exact CMSIS tests spanning 1/2/4/8
strides, 1/3/33/65/257 taps and zero/one/three prefix blocks, checks allocation
counts and rejected input. Full-wrapper tests additionally exercise the actual
polyphase and decimator compositions.

A nonlinear chain cannot initialize the downsampler from raw base history:
its history must contain actual clipped high-rate interpolator output. The
Fatstack adapter primes the upsampler then reconstructs the final 32 base
frames of that signal with unchanged knee interpolation and clipping. It avoids
computing discarded downsample outputs, but does not eliminate nonlinear work.
CMSIS struct layout/version is inherited from the current local optional
backend. Package/API integration and review remain pending.
