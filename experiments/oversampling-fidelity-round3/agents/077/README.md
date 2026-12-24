# Worker 077: physical-rate qualification

The guardband is normalized, so its declared passband ends at 18.375 kHz at
44.1 kHz. Frozen supplemental actual-plugin probes show about −0.0425 dB at
18.5 kHz, −0.285 dB at 19 kHz, −0.932 dB at 19.5 kHz and −2.26 dB at 20 kHz.
All fourteen supplemental tone/fullband objectives fail and remain in result.json.
These are small-signal engineering probes, not hearing thresholds.

The prospective 0.01 dB paired-response hypothesis also fails: each individual
quantized FIR has approximately 0.0092 dB ripple, which compounds to approximately
0.0185 dB. An explicitly post-output exact multirate response diagnostic finds
32-frame linear phase with error below 3e-14 radians in Float64 frequency
arithmetic. Whole-plugin startup impulse ratios include changing controls and
must not be treated as stationary LTI transfer functions; all thirty such
original failures remain. Secondary finite-window tone projections also have
leakage; the independent exact FIR calculation corroborates attenuation.

The actual offline reference impulse is within 0.00170 dB through 0.45 times
sample rate, with its declared 128-frame delay. Its paired response is already
about −12.05 dB at 0.49 times sample rate and −37.37 dB at Nyquist. It cannot
supply a flat fullband oracle. Factor64/128 small-signal impulse convergence is
retained, without extending that result to nonlinear convergence or upstream DSP.

The plan was written before outputs; pre-output hashes are separate. Full
stereo records and impulse outputs are retained in the private scratch NPZ.
Worker 076's manifest hashes before and after are identical; its inputs were
not edited or rerendered. No production, dependency pin, SDK, device, CPU
measurement or listening change was performed. See result.json for commands,
hashes, every failure, scope limitations and runnable artifacts.
