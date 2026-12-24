# Private shared API proposal

`dsp_lab::runtime::adaaFirst(x, previous, integral, curve)` is staged in
`/private/tmp/fatstack-r3-072/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_adaa1.hpp`.
This reuses the earlier proposal rather than creating a second generic framework.
The new experiment changes the consumer's FIR length and correction objective.

Inputs and callables are explicit. The caller owns and resets `previous=0` per
channel; the helper has no allocation, persistent state, clock, or plugin policy.
Finite inputs and compatible primitives are required. At differences below
`1e-7 * max(1, abs(x), abs(previous))`, it uses the curve at the midpoint to avoid
catastrophic subtraction. Otherwise it uses the divided difference. This is a
numerical approximation. It adds half a sample of linear delay at its call rate.
No nonfinite/overflow/Float exception or exact Float-law equivalence is promised.

The consumer evaluates both primitive endpoints with the current knee. This is
a frozen-parameter interpretation, not a derived antialiasing solution for a
moving knee. Its primitive includes the required `k*(abs(x)-k)` term. The k=1
extension is explicitly the limiting hard plateau, whereas the production
Float/MAX law may differ in its tiny transition. Stable logcosh avoids exponential
overflow but does not make primitive subtraction accurate for nearly equal huge
inputs. The numerical ramp and switched-knee checks establish finiteness only.

Delay budget: 65-tap interpolator contributes 16 base frames; 64-tap even symmetric
decimator contributes 15.75; first-order ADAA contributes .25, totaling 32.
The decimator is redesigned prospectively using a bounded passband secant target,
not a measured fitted gain/delay. The numerical experiment retains both corrected
and uncorrected even-length versions. No product filter, kernel, dependency or
parameter has changed.

The output is not guaranteed bounded to the clip plateau after FIR reconstruction.
Contract checks are the three small-signal gain/phase probes, five full original
startup/silence/tail records per variant, four static-knee finiteness checks and
one moving-knee finiteness diagnostic. Mono records are not stereo qualification.
