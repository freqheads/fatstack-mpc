# 088: negative arithmetic controls

Eight fresh native builds use actual `runtime_filters.hpp` and
`runtime_smoothing.hpp` copied byte-for-byte from the corrected CMSIS private
DSP Lab tree. This tiny stereo consumer runs 24,576 frames including 32 startup
silence frames, target automation, a reset at frame 12,000 and a zero-input tail
from 18,000. No output words are omitted, fitted, normalized or aligned.

All eight repeated-run controls are byte exact. Under contraction-off,
sequential versus grouped has 21,253 mismatching Float32 words and sequential
versus explicit fused has 20,519, out of 49,152. Under native clang defaults the
corresponding counts are 22,372 and 13,779. Direct versus noinline extraction is
exact under both policies: this boundary did not produce a counterexample.
Cross-policy sequential output differs in 19,958 words. All ten comparisons,
first mismatch indices, maximum absolute residuals and output hashes survive
in `result.json`; no output corpus is retained. These results demonstrate that
the exact-word gate can reject the chosen negative controls without mistaking
repeat instability for arithmetic sensitivity.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/088/run.py
```

The first eight builds failed because the installed clang did not discover
`cmath`; `result.json.attempt1`, `plan.json.attempt1` and `run.py.attempt1` preserve
that attempt. The final recipe explicitly supplies the existing Command Line
Tools libc++ include directory. `plan.json` is written before compilation and
records the exact source hashes, variants and numerical policies. Executables
and private copied headers are temporary at `/private/tmp/fatstack-r4-088`.

## API and numerical contract

No new reusable API or extension is introduced, so no DSP Lab patch is needed.
The consumer composes existing
`biquadValue<BiquadArithmetic,float>(x,b0,b1,b2,a1,a2,x1,x2,y1,y2)` and
`smooth<float,SmoothingForm::delta>(state,target,coefficient)` APIs. Coefficients
are normalized with a0=1; values and history are finite Float32. The caller
owns two channels' initialized histories, per-sample target cadence and reset.
Processing has no heap allocation, errors or added delay. Variant 1 imposes a
noninlined consumer call around the unchanged shared biquad. Variants 2 and 3
select the existing grouped and explicit `std::fma` policies. They are deliberate
negative controls, not preservation candidates. Fixed coefficients and control
mapping belong only to this diagnostic consumer.

CMSIS, SDK, Faust, Signalsmith and other vendor kernels are explicitly excluded
from compilation. This is not a complete FATSTACK or oversampling-core render,
and does not resolve historical 8 kHz Color, 44.1 kHz startup or high-frequency
response failures. There are no CPU timings, target parity, fidelity, listening,
hardware, installation or promotion claims. Nothing changed outside agent088
and its owned temporary stage; no jobs remain running.
