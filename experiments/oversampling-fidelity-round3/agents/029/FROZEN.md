# Prospective certificate
Use actual guardband Float32 coefficient bytes promoted to Float64 and current
80-frame controller history plus entire known 16-frame chunk. Compare complete
causal 2x/4x shifted-tanh limiter outputs including startup/tails, interpolated
knee and delayed output gain. No controller access to either rendered output.
Joint bound uses input level, finite-window variation and adjacent-difference
bound; clipping residual covers generated harmonics. Engineering absolute error
gate 1e-4, matching worker024; no hearing interpretation. Negative controls use
HF/variation alone, Color alone, and no history. Retain all false-safe witnesses.
No transition/controller integration or floating-point theorem. Physical detector
scan/arithmetic counted; dual renders are offline validation only.
