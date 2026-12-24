# Worker 048: certified native cold start

This private prototype starts a selected oversampling ceiling on delayed native
1x only when reset history is known zero. An explicit initialLinearPermit
bypasses the normal quarter-second reduction hold. The first actual unsafe
sample clears this permit permanently until reset, warms at most 64 prior
frames, and selects the nonlinear ceiling immediately. Later reductions use
the existing causal hold and fade. Cap changes after initial selection and
rate changes revoke the permit conservatively. Nonzero history cannot obtain
it merely by selecting an oversampled mode.

This intentionally changes initial linear response; it is not old fixed8x
preservation. 55 direct policy checks pass, covering five sample rates,
hot frame zero, right-channel NaN, maximum finite input, hold, reset, factor
and rate changes. All 28 complete wrapper prefix pairs pass strict zero
before onset minus 32 frames, at callbacks 1/37/128/511.

17 of 20 complete short quiet HF records are word-exact to current fixed1x.
Three 44.1 kHz callback 37/128/511 records fail that exact gate with residual
peak -68.678 dBFS and residual RMS -89.422 dBFS. They pass the existing
engineering screen, but that does not erase the exact failures. Localization
is outstanding; no universal cold equality claim is made.

Actual SDK chunk dispatch and released legacy automation compare 12288
words exactly. Both the original low-input mono assertion and an additional
forced-hot sharing test pass. The original test makes later factor changes,
so its sharing count does not prove FIR work during the initial quiet span.

Run run.py then measure.py with the Python in resources.json. These create
only this worker's private temp stage. policy.cpp and coldstart.patch retain
the implementation and direct witnesses. result.json records commands,
hashes, scalar metrics, full failures and local dense-record location.
DSP Lab primitives are reused unchanged in a private copied source tree;
this plugin-specific policy does not introduce generic infrastructure.
No CPU, device, listening, full-chain reference or production claim is made.
