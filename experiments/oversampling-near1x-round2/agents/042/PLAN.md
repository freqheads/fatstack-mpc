# Near-mono nonlinear residual sharing

Frozen before rendering: evaluate `Rout=Rup+(clip(Lup)-Lup)` only when a
per-high-sample residual error bound fits a declared absolute post-gain budget.
The real soft-knee residual has derivative in [-1,0], so its difference is at
most `abs(Lup-Rup)`. Propagate all accepted errors through the absolute FIR,
including retained history. Keep full stereo startup, transients and tails.
Use current Float softClip with private worker001 Float FIR APIs; this is an
isolated mechanism test, not a claim of integrated CMSIS performance.

Compare factors2/4/8, post gains1/4 and budgets1e-5/1e-4 on near-mono, sparse
decorrelation, cancellation and near-zero records. Preserve an unchecked
residual-sharing negative control. Float/libm allowance is empirically checked,
not a universal proof. No clocks, fitting or new quality-target claim.
