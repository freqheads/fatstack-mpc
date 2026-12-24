# Actual sparse residual work audit

The four original stereo upstream captures, rather than quiet toy inputs, were
passed through worker017's existing CMSIS Float32 interpolation and Hermite
clip stages. Each exact nonzero Float32 `clip(U)-U` was counted by phase.
Worker036's current plus 64 preceding base inputs bound (`abs <= 8`) controls
per-channel fallback. Complete records are retained. The second repetition is
a warm limiter reconstruction, not a new warm upstream capture. Its counts
equal cold counts because the original records drain history.

| Case | Residual event density | Fallback channel frames | 2x FIR MAC ratio | 4x ratio | 8x ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| Quiet bass | 0% | 0% | 1.000 | .752 | .626 |
| Busy transients | about 5.11% | .62836% | 1.023 | .777 | .652 |
| Quiet to hot | about 16.20% | .05832% | 1.081 | .833 | .707 |
| Silence wake | about 6.03% | 0% | 1.030 | .782 | .657 |

The ratios include every interpolation tap MAC, 65 extra base FIR MACs on each
safe frame, every sparse event scatter MAC and all fallback direct-decimation
MACs. All high-rate clipping samples remain. Event scatter includes pending
contributions beyond the end, as the actual036 implementation schedules them.
The comparison direct graph uses the same factor and guardband coefficients.

There is no FIR arithmetic opportunity at 2x even before detector/history,
pending-buffer, copying and other overhead. The higher-factor counts warrant
at most further investigation, not a CPU claim. Worker036's failed exact
arithmetic gate remains unresolved. No wrapper integration was attempted.

Run `run.py` with the interpreter in `resources.json`. It reuses the existing
017 stage library and original085 capture arrays. `PLAN.json` freezes the
method; `result.json` retains exact scalars, hashes, failures and limitations.
Dense residual arrays stay in `/private/tmp/fatstack-r3-041/residuals.npz`.
