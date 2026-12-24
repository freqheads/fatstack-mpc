# Worker 014 frequency error budget

Run `run.py` with the campaign Python and single-thread environment recorded in
`result.json`. PLAN.json freezes 14 fresh asymmetric stereo probes, covering
375 Hz through 23.988 kHz at quiet and hot levels. These do not duplicate the
original four coordinator workloads. Both actual guardband libraries run at
1/2/4/8; all 112 complete output records are retained locally.

Complete raw records and separate analytically padded records remain primary.
The 4096-frame coherent region is a secondary diagnostic, with complex desired
harmonics and phase separated from finite folded harmonic witnesses. Folded
witnesses are residual components relative to the long reference, not an
absolute all-orders alias measurement. No delay, gain or normalization is fit.

The quiet 22.008 kHz 8x comparison loses 28.46 dB relative to 1x in whole-record
error and attenuates its desired fundamental by 3.08 dB relative to the long
reference. Quiet 20.004 kHz also retains a small adverse comparison. Conversely,
the hot 9 kHz 8x comparison improves whole-record error by 33.29 dB. Factor alone
therefore does not certify a uniform fidelity improvement.

At 23.988 kHz, the long reference strongly attenuates the desired component;
8x is approximately 23.8 dB above that tiny reference fundamental in the quiet
case despite an aggregate RMS improvement. That improvement must not be read
as a flat fullband passband result. The hot 22 kHz 32/64 reference convergence
residual is about -69.90 dBFS: this reference is qualified, not exact.

The existing DSP Lab `harmonic_components`, signals, provenance, metrics and
audio_workspace APIs cover the mechanism. No new generic API or shared patch
was needed. This thin plugin-specific runner owns fixtures, controls, captured
clipper ABI, factor choices and engineering failure policy. The source and
installed shared module hashes are in the result.

This is a captured-input clipper projection. Upstream compressor/color aliases
remain. No CPU timing, hearing, MPC, whole-chain oracle or production readiness
claim follows. No production, pins, device or shared checkout was changed.
