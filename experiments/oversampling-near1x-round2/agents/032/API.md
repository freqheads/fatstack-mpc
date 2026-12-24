# Private DSP Lab proposal

`dsp_lab::runtime::ResidualAdaaFirstOrder::process(double x, Residual residual,
Primitive primitive, bool alignLinear) noexcept -> double` owns one previous
input, initially zero. `reset(previous=0)` sets that state. Callables are
nonthrowing, finite real functions; `primitive'(x)=residual(x)`. Inputs and
primitive/intermediate magnitudes must remain representable doubles. No
allocation, buffers, global state or FP environment changes occur in the class.

It evaluates the residual divided difference between previous/current inputs.
For `abs(dx)<=1e-8*(1+abs(x)+abs(previous))`, it substitutes midpoint residual;
this policy is an approximation, not universal numerical certification.
`alignLinear=false` adds current x; `true` adds their mean. True introduces a
half-input-sample linear delay and cosine droop. With 2x high-rate invocation,
that is one quarter base frame, additional to FIR latency. There is no hidden
fractional alignment or phase correction. Nonfinite and huge integral domains
are caller responsibilities, not covered by this prototype.

`stableLogCosh(double)` uses `abs(x)+log1p(exp(-2*abs(x)))-log(2)` to avoid
exponential overflow for the bounded experiment. This is scalar double math;
platform libm and explicit production Float/FMA softClip differ.

The Fatstack adapter owns its real scaled-tanh residual/primitive, knee0.7,
Blackman .46 filter recipe, topology and engineering screens. FIR processing,
signals, scoring and provenance reuse existing DSP Lab APIs. This is isolated
native Apple ARM64, not a full SDK wrapper, published package or production pin.

Reproduce with the campaign Python `python agents/032/run.py` from its absolute
path. `contracts.cpp` checks divided differences, reset/linear alignment and
stable-logcosh behavior; both wrapper chunking and ASan/UBSan are retained.
