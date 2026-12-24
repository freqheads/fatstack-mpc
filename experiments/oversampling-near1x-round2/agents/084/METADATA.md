# Reference metadata clock

This is an offline clipper reference with a declared 128-base-frame delay. It
is not a 32-frame product replacement. The filter has `support*factor+1` taps
and symmetric coefficients, so each leg has group delay `support/2` base frames.
At high-rate sample `j=n*factor+p`, the interpolation filter's centered input
time is `n-support/2+p/factor`. The metadata recipe samples the piecewise-linear
base-rate knee at that same time, clamping prehistory to knee[0]. The subsequent
symmetric decimator contributes another support/2 frames. Thus old support32
and new support128 differ analytically by96 frames; this is determined before
rendering and is not fitted alignment. Comparisons pad the complete old record
by96 frames at the start and the complete new record by96 frames at the end.
Raw uncompensated comparisons are retained separately.

This argument establishes the declared mathematical phase convention. It does
not establish that linear interpolation is the only valid model for arbitrary
control steps, reproduce the product's dynamic control response independently,
or prove each implementation index. Long64/128 convergence exercises the same
metadata implementation, so shared mistakes could cancel. The constant-zero
invariant and fresh step/alternating knee cases are bounded checks, not an
independent time-varying whole-plugin oracle. The captured limiter input already
contains upstream compressor effects, including any folded aliases.
