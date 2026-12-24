Worker054: high-rate interpolation of base-rate compressor gain

The native diagnostic computes the actual envelope and gain curve only at base rate, then interpolates the gain for multiplication. This differs from worker052, which interpolates the envelope then evaluates the nonlinear curve at high rate. Three stationary periodic records pass the original1x-vs2x engineering screens; the2x residual against the explicitly gain-interpolated128 reference improves12.19–17.61dB.64/128 convergence is−161.63 to−183.78dBFS. These are complete returned periodic records after8 explicitly declared warm periods, not full-core cold-start/tail evidence.

The synthetic alternating metadata witness shows why these interpolation orders are different; it is not asserted reachable from the production detector. See result.json for retained original-target disagreements. Twelve shared metadata contracts pass.

Reproduce with the interpreter and run.py command in result.json. All generated binaries/dense records remain in /private/tmp/fatstack-r2-054. The new generic interpolation API and tests live in its private DSP Lab tree and are reconstructed by run.py/dsp-lab.patch. Existing052 periodic Fourier mechanism is reused unchanged. No whole-plugin CPU, hardware, listening, causal32frame latency or production promotion is claimed.
