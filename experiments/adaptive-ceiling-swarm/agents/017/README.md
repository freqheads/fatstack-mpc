Private endpoint pruning candidate based on worker014, retaining DSP Lab CmsisFirF64.
The57-tap symmetric crop has28-frame delay; routing its input through4 frames of
existing Fatstack history restores32-frame delay. Warm replay remains64 frames,
covering the cropped kernel plus offset. No delay fitting or gain fitting.

For bounded input |x|<=M, deleting endpoint coefficients D gives exact-arithmetic
|delta y|<=M*sum_D|g[k]| = M*2.851912600005986e-8 before final gain.
Final gain multiplies the bound. Double accumulation and Float conversion must
also be included for an implementation certificate; full-wrapper scores retain
their actual effects. No arbitrary CPU/fidelity budget is claimed approved.

16 actual complete wrapper cases pass existing screens versus fixed ceiling8,
unpruned014 and original auto;48/96kHz, callbacks37/511, quiet bass,
near-Nyquist, wake and noise automation. Worst ceiling residual is-156.54dBFS
peak,-177.00dBFS RMS. No timing, hardware or listening claim.

Run run.py using the campaign pinned DSP Lab Python. Requires worker014 private
unpruned binary and documented baseline host/CMSIS objects. The staged candidate
and executable are /private/tmp/fatstack-swarm-017; candidate.patch is reviewable.
