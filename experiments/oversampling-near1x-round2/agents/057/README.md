# Near-constant FIR proposal

Preservation-track isolated experiment; no changed reference target. Run `run.py`
with the pinned study interpreter. It stages a private DSP Lab API and native
shared softClip bridge under `/private/tmp/fatstack-r2-057` and writes `result.json`.

For base input x within radius r of c across the **entire combined support**,
interpolated deviation from the phase-period constant solution is at most
`r * max_phase(sum(abs(up_phase_taps)))`. The ideal fixed-knee softClip is
1-Lipschitz: below knee its derivative is 1, above knee it is sech², including
the continuous knee boundary. Applying the downsampling FIR gives a bound of
`r * up_phase_L1 * down_L1`. Constant steady output must be computed from the
clipped phase-period solution, not assumed to equal clip(c): phase DC gains
need not be exactly one. No startup samples are discarded: the prototype uses
the reference path until the full support is eligible.

The study tests actual compiled Float softClip with Float-quantized coefficients
but double FIR accumulation. The separately stated Float allowance is empirical,
not a proof of all libm/Float/CMSIS errors. Production eligibility therefore
remains blocked on that certificate and a truthful FIR-history advancement and
handover implementation. Float coefficient generation here follows the current
topology analytically; exact binary coefficient identity is not claimed.

Worker011 starts after clipping and certifies **bitwise constant** current input
and retained FIR history, permitting an exact ordered Float MAC reuse. This
proposal starts at limiter input, supports a nonzero radius, and consequently
allows nonzero approximation error. It cannot inherit011's exactness or omit
its history checks. It is neither a saturation-only shortcut nor a replacement
for011's proven plateau case. Detector, history maintenance, replay and transitions
have no measured CPU result here.
