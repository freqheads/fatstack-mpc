# Private proposal: CmsisStereoBlocksF32

`configure(coefficients, maximum, stride)` allocates two independent CmsisFirF32
states. Arguments and coefficient ordering inherit that API. `reset()` clears
both states. `process(left, right, outLeft, outRight, counts, blocks)` receives
arrays of nonoverlapping planar Float32 block pointers and sample counts, all
valid for the call. Each count must be <= maximum and divisible by stride;
output capacity is count/stride. Empty blocks are accepted. Configuration must
precede use. No allocation occurs during process/reset. An invalid later block
can return false after earlier blocks have advanced; validate descriptors first
when atomic validation is needed. Invalid outer pointer arrays are outside contract.

The changed execution is block-major/channel-minor rather than channel-major/
block-minor. Each CMSIS call keeps its original per-channel block count and
coefficient/state pointer. This preserves arithmetic and latency for this
schedule but still requires two CMSIS calls per stereo block. There is no
channel-count or second-state argument in arm_fir_f32/arm_fir_decimate_f32.
Concatenating streams into one call connects histories and is invalid. No
resampling latency or postgain is introduced here. No concurrency or aliasing is
supported. Rounding, signed zeros, subnormals and nonfinite behavior are inherited
unchanged from the compiled vendor kernel. This is not a sanitizing boundary.

Runnable bounded example: the retained agents/049/probe.cpp compiled by run.py.
The proposal is private and is not a consumer integration or performance claim.
