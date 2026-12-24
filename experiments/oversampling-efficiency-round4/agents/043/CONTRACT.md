# Private constrained symmetric FIR proposal

`dsp_lab.constrained_fir.phase_constrained_lowpass(taps, factor, pass_edge,
stop_edge, *, pass_points=1025, stop_points=4097, stop_weight=100.)` returns an
owned Float64 coefficient vector and solver diagnostics. Edges are cycles per
base-rate sample; the high-rate sample clock is `factor`. Multiply interpolation
coefficients by `factor` after zero stuffing. Every residue-class sum is constrained
to `1/factor`, so every interpolation phase has unit DC gain. Symmetry gives
`(taps-1)/(2*factor)` base samples delay per filter. Decimation has unity total DC.

The API allocates offline matrices and calls SciPy SVD least squares. It has no
persistent state, reset, clock, filesystem, runtime dependencies beyond analysis
NumPy/SciPy, or hidden acceptance policy. Caller owns arrays and applies dtype
quantization. Invalid geometry/order/weight raises ValueError; backend numerical
failure propagates. Dense LS does not guarantee continuous-band minimax bounds.

Example: `h, report = phase_constrained_lowpass(257, 8, 20/48, 28/48)`.
Those example edges are an unapproved engineering hypothesis, not a product spec.
A pair has 32 base frames delay. Consumer must check quantized phase sums,
individual responses, intersample/image behavior and complete nonlinear graph.
Behavioral checks: `python -m unittest discover -s tests -p test_constrained_fir_008.py`.
No CPU, Float32 arithmetic, device or listening qualification is implied.
