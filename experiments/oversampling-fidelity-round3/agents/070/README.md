# 070: native-anchored elapsed reference stage

This is a completed compiled stage experiment, not a full-chain oracle. `run.py`
builds `probe.cpp` against the actual unchanged 071 DynamicsMath and
HighpassControl sources and installed DSP Lab smoothing API. No production,
shared checkout, pin, device or previous record changed.

The reference retention is the actual native decay raised to `1 / ratio`.
The unity branch calls original arithmetic. Ratios 1/2/4/8/16/32 were checked at
44.1/48/96 kHz native rates, on unit/silence/recovery compressor and control
steps, retaining every matching native-frame boundary. This deliberately
preserves the actual rate-specific native timing rather than replacing it
with nominal .00269/.0329 second settings.

All 18 declared stage screens pass. Compressor maximum absolute discrepancy
is 2.4547e-13, with zero unequal native-branch steps. Double control reference
maximum discrepancy from native Float accumulation is 1.3552e-6. A negative
higher-rate Float control path fails the declared 1e-5 stage screen in 12 cases;
its worst discrepancy is 3.0584e-4. These are numerical stage screens, not audio
acceptance thresholds. At 48 kHz the preserved actual compressor attack/release
time constants are 2.47143/30.22795 ms; they remain invariant under the proposed
reference ratio. HP control's actual native time constant is 10.01037 ms.

This evidence does not erase 005 or 071. Callback-relative 64-frame absorption
and sleep, 32-active-frame coefficient/ramp/bias clocks, actual filter
coefficients, initialization and wrapper clocks still need explicit policies
and complete records. No passband, phase, alias, convergence, quality-over-1x,
CPU, hardware, hearing or production-readiness result is claimed.

Run using the Python executable in resources.json and this directory's run.py.
Commands, actual-source/binary/input/dependency hashes and all scalar records
are in result.json and clocks.txt. The disposable executable is
/private/tmp/fatstack-r3-070/probe. No dense audio records were produced.
