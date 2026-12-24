# Experimental bounded symmetric FIR

`dsp_lab::runtime::BoundedSymmetricFirF32` owns Float32 coefficients/history.
`configure(coefficients, maximum, stride, bound=1.00001f)` accepts newest-first
coefficients and phase-zero output stride. `process(input, output, count)` consumes
all samples including decimation tails. Count must divide stride, fit capacity,
and pointers must be valid for nonzero count. Input/output must be disjoint.
Configuration, reserve and reset occur outside realtime processing; process does
not allocate. Reserve preserves history, reset clears it. Copy accepts identical
coefficient bits, bound, stride and capacity only; copies history without counters.

Configure requires bit-identical mirrored coefficient words, including signed
zero, finite coefficients and bound, and conservative twice-bound L1 safety.
Processing additionally scans all retained history AND every incoming sample
for finite magnitude no greater than bound. Eligible blocks use ascending
first-half pair preaddition/MAC and center last. Others use ascending newest-first
ordered MAC, retaining unsafe samples in history so subsequent blocks cannot
prematurely regain eligibility. Unsafe arithmetic is not sanitized; IEEE NaN
propagation/recovery follows finite-support ordered arithmetic.

Strict Float/FMA/denormal settings remain caller policies. Reassociation changes
rounding, so neither ordered-reference nor CMSIS exact equality is promised.
Ordered fallback is not a CMSIS reduction. The postclip Fatstack caller supplies
a bound close to one; upsampling and fused paths remain CMSIS. No timing evidence
exists. Generic safety checks and full-history scans may cost more than saved MACs.

Validation retains the prior FLT_MAX preaddition overflow witness and history
washout, reset/reserve/copy checks, and 36 numeric blocks using actual guardband
2/4/8 coefficient sets. Whole-plugin waveform/state qualification is pending.
