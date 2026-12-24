# Stage-separated guardband analysis

The actual CMSIS Float32 interpolation, shared Hermite clipper and CMSIS output FIR reconstruct all six retained actual fixed outputs exactly (zero peak and RMS error). This is a decomposition of actual captures, not a replacement full-chain oracle. No new generic API is introduced.

Full-record preclip image/baseband energy is −33.03 dB for the biased HF two-tone capture and −26.87 dB for the hot 22.008 kHz capture. The output FIR reduces postclip above-base-Nyquist energy by 31.10–31.65 dB and 42.17–42.87 dB respectively. These are different measurements: the latter cannot undo nonlinear lowband products created by interpolation images. Above-Nyquist postclip content combines images and out-of-band desired nonlinear harmonics; it is not exclusively alias energy.

The 22.008 kHz desired fundamental also loses about 1.54 dB in the output filter alone. Rejection numbers must therefore be presented alongside desired-response losses. Component magnitude and absolute phase are retained before clipping, after clipping and after filtering. The 1 kHz projection is desired difference-frequency content only for the two-tone case; on the single-tone case it is a leakage witness.

`PLAN.json` declares delays/domains and records a secondary-window correction: the original 2560-frame HF two-tone projection was noncoherent, so it was replaced with a deterministic 2304-frame interval containing exactly 48 cycles at 1 kHz. Complete original stereo records and primary energy/reconstruction metrics never change. No fitted gain, delay, normalization or primary trimming.

Run the compile command retained in `result.json`, then `run.py`. Stage arrays remain in `/private/tmp/fatstack-r3-017/stages.npz`, with hashes retained. No CPU timing, hearing/hardware claim, production/pin/device changes or universal fidelity certificate.
