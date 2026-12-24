# Curvature quadrature budget

`CurvatureQuadratureBudget::evaluate(a,b,k0,k1,m,n)` bounds the difference of composite trapezoidal averages at subdivisions m,n on one affine signal segment. Inputs are finite scalar endpoints, fixed knee 0<k<1, positive integer subdivisions. Output is a validity flag and nonnegative absolute amplitude budget. Invalid inputs return false and infinity. No allocation/state/reset/latency is involved.

For signed soft clipping with an exact tanh tail, |f''| <= 4/(3 sqrt(3) (1-k)). The affine-segment trapezoid errors to the continuous integral are bounded by M(b-a)^2/(12m^2), so sum the two bounds. A segment wholly inside [-k,k] is exactly linear. This is an exact-real mathematical statement; numerical rounding needs a separate budget. Knee automation is rejected because its derivatives are absent.

This API is NOT a factor-selector certificate for FIR interpolation or decimation, FIR passband differences, time-varying controls, finite-history state, LUT approximation, or alias energy. Those require independent valid bounds and references. A zero local curvature budget does not remove linear filter response differences. Example: evaluate(-0.2,0.2,0.9,0.9,2,8) returns a valid zero affine-model budget; it cannot permit arbitrary 2x/8x plugin interchange.
