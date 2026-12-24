# 080: current candidates under two incompatible reference policies

This completed bounded numerical comparison uses the original complete stereo
quiet-bass fixture and nine actual guardband, balanced and sparse050 candidate
records. It reuses the existing 071 private unclamped wrapper for fresh 8x/16x
whole-chain records. No source, dependency, production, device or prior artifact
was changed. Controls and inputs are immutable and checked by hash.

The whole-chain reference fails 8x-to-16x convergence at **-24.502 dBFS** RMS
residual. Its fixed-44.1k compressor decay, HP Float clock and internal cadence
remain unqualified. This is an actual changed-clock render, not an independent
absolute oracle. The earlier 005 clamp witness remains valid; removing the
clamp alone never solved elapsed-time policy. The 070 Double stage result does
not qualify full-chain filters/cadence and its Float negative controls failed.

Against the captured-limiter projection, guardband and sparse050 improve RMS
error over 1x by about **2.3077 dB** on this fixture; balanced is identical to 1x.
Against the unqualified whole-chain render, their differences from 1x are only
-0.0000132 dB at 8x and +0.00000510 dB at 16x. Six formal improvement-sign
disagreements are retained, but these tiny whole-chain deltas are numerical
measurements, not meaningful superiority or inferiority claims. The large
reference disagreement and failed convergence invalidate using these results
to overrule the scoped clipper projection or qualify a universal oracle.

All raw high-rate outputs, downsampled outputs, analytically padded references,
input and candidate records remain in `/private/tmp/fatstack-r3-080/records.npz`.
Delay is prospectively declared: candidate/whole-chain 32 base frames, clipper
128; zero padding retains complete startup/tails. There is no fitted delay,
gain, normalization or trimming. Original gates are unchanged. Filter-target
differences also affect residuals; this is not an alias-only metric.

Run from the repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/080/run.py
```

`result.json` retains all 18 numerical comparisons, failures, commands and raw,
source, binary, input and dependency hashes. Installed DSP Lab provenance and
audio-workspace APIs are reused; no reusable kernel was introduced. This one
held-control record establishes no full-corpus ranking, CPU, listening,
hardware or production-readiness result.
