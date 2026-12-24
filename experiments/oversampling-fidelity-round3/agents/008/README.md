# Worker 008: isolated guardband feasibility, not product qualification

The frozen 20 kHz pass / 28 kHz stop hypothesis at 48 kHz passes the declared
isolated filter gates after Float32 coefficient quantization. Each 257-tap filter
has at most 0.009253 dB passband magnitude error and stopband below −96.739 dB.
Symmetry preserves a total 32-frame analytical delay; DC and per-phase sums pass.
Individual constraints avoid worker 006's product-only gain redistribution.

This does not solve the user objective. Complete startup/tail stereo clipper
projections at quiet 18/20 kHz worsen error against the longer reference by
8.46/9.45 dB relative to 1×. Hot 18/20 kHz improve by 21–30 dB. At 22 kHz,
quiet and moderately driven cases worsen by 34.46 and 7.31 dB. At 24 kHz the
individual response is −9.77 dB, failing the retained old −75 dB stopband gate;
product magnitude error reaches 19.54 dB in the retained 20–24 kHz band. Nothing
labels that range inaudible. Reference convergence is particularly poor near
Nyquist and all 1025/2049 diagnostics remain in result.json.

The reference is a fixed-knee clipper projection only, with complete records and
analytical padding shown separately from raw mismatched-delay residuals. It does
not qualify upstream compressor behavior. Convolution uses Float64 arithmetic
with Float32 coefficients; actual runtime Float/FMA and complete plugin probes
remain untested. Canonical 001 and matched fixed 004 provenance is retained;
004 was not substituted for a newly integrated candidate.

Generic design code, docs and two passing behavioral contracts are staged in
`/private/tmp/fatstack-r3-008/dsp-lab`, reconstructable from `dsp-lab.patch`.
Use the exact command in result.json. DSP Lab provenance, workspace and RMS APIs
are reused. No CPU timing, hearing claim, device access, production/pin change,
Git operation or shared checkout modification occurred.
