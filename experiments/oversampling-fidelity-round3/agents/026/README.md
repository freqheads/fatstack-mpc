# Worker 026: linearity does not remove filter error

The private explicit-input DSP Lab proposal separately bounds interpolation
overshoot, nonlinear residual, and the removed up/down FIR response. All20
complete stereo-channel/filter records satisfy the real-arithmetic inequality
to1e-12;8 quiet cases certify linearity. This is a Float64 numerical check of
a real-arithmetic certificate, not a runtime Float/FMA safety certificate.

For quiet700Hz, old-filter bypass peak differences are0.00252/0.00559; new008
filter differences are0.00130/0.00288. Startup and tails remain in the records.
Removing filters changes the result even though clipping is inactive. The
bound is intentionally conservative and does full convolution, so it does not
establish cheap control or a usable performance win. No approved fidelity
threshold permits a1x switch; no route0 integration is proposed here.

Reference1025/2049 convergence, original unaligned errors, fullband high
frequency cases and hot-history witnesses remain in result.json and disposable
records. The reference covers the clipper only, not the upstream compressor.
Worker008's old24k stop failure remains unchanged. No timing, listening,
hardware, source/pin/install/restart or production changes.
