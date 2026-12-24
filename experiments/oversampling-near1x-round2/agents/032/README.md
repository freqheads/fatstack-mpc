# 032: aligned residual ADAA

Rejected isolated native prototype, not a full wrapper. Both old8x and direct2x
preservation panels score 0/6. Aligning the linear term to its residual divided
difference fixes the branch mismatch in the earlier unaligned proposal but
becomes full first-order ADAA: low-frequency delay is 32.25 base frames, and
additional linear attenuation at20kHz is about2.007dB. No fractional fitting or
silent compensation was applied.

Against the independent longer reference, aligned20kHz linear/clipped residuals
are42.75/12.55dB worse than1x. Alternating input improves28.56dB; that exception
does not override the delay/passband failures. Original records include startup,
attacks and tails. All twelve chunk1/37 comparisons are exact. Generic contracts
and ASan/UBSan pass. Prior025 unaligned failures remain retained and hashed.

Run `run.py` with the campaign interpreter. It reconstructs the private DSP Lab
header from `runtime_residual_adaa.hpp.txt`, compiles the isolated adapter, tests
and records sources/binary/input/raw hashes. `dsp-lab.patch` includes the generic
API, contracts and documentation; no shared checkout or production pin changed.
Raw diagnostic numeric arrays remain under `/private/tmp/fatstack-r2-032`.
No CPU timing, full-plugin fidelity, hardware, listening or near1x claim.
