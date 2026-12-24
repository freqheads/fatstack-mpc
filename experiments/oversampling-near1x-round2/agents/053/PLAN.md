# Worker053 frozen diagnostic

Hypothesis: a degree4 binomial gain residual in normalized excess e=(level/threshold)-1 over [0,.125] can replace the production approximate log2/exp2 compressor reduction locally. Outside that interval preserve production calls. This intentionally substitutes a real-power approximation for production fastapprox arithmetic and must retain resulting failures. No compressor clock or clipper behavior changes are proposed.

Primary isolated compressor records use actual linked peak/envelope and Float gain law with complete stereo startup/attacks/tails. Secondary periodic instantaneous-level transfer isolates potential upstream gain-curve aliasing, not actual Fatstack's slow envelope alias magnitude or a full plugin reference. Independent ideal Fourier downsampling of64/128x periodic transfer retains convergence and direct1x residuals. No CPU clocks or whole-wrapper/hardware claims.
