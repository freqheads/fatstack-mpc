# Independent stationary harmonic-fold check

This is new evidence using R2-082's existing private quadrature API, not a new
algorithm. PLAN.json freezes new coherent bins, knees, amplitudes and current
BALANCED coefficients before numerical evaluation. No generic API was added.
The reused API remains in the private 066 DSP Lab stage. Its existing contract:
caller supplies an odd half-wave-antisymmetric scalar law and interior
breakpoints; finite sine synthesis has no fitted gain, phase or latency;
quadrature errors are estimates, not interval certificates.

18 cases completed. The pure-sine analytic model passes the -90 dB diagnostic
for all 12 cases at bins 113 and 821. All six bin941 cases fail it; worst model
residual is -37.674 dBFS. Interpolation images cannot be omitted near the
transition band. The retained 511-versus255 check fails its -100 dB diagnostic
in seven cases, so the truncated series is not a universal certificate either.

Hot bin821 (19242.1875 Hz at48k) improves over1x by21.24/22.67/35.43dB at2/4/8x
against the independent ideal target. Quiet cases all worsen against their
nearly exact1x baseline; these relative numbers are not audibility judgments.
Bin941 has3.271dB linear product attenuation and hot cases worsen0.37–0.47dB.
Desired harmonic loss and folded aliases are retained separately in result.json.
The low bin113 hot desired-error includes harmonics outside the20k guardband,
so its residual cannot be called an alias-only metric.

Convolution is scipy Float64 with actual quantized coefficients; the nonlinear
block is the actual compiled BALANCED Float Hermite implementation. This does
not qualify CMSIS arithmetic or the full source3 pipeline, upstream compressor,
startup/tails, adaptation, hardware, hearing or CPU. The same normalized cases
are labeled at44.1k;20/48 means18375Hz there, not an absolute20k guarantee.

Run the command retained in result.json. Dense diagnostic arrays and dylib stay
in /private/tmp/fatstack-r3-066; no audio assets were created. One initial probe
invocation failed because its upfirdn call omitted up=factor; that harness error
was fixed before any successful numeric result was recorded.
