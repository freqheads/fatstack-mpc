# 075: reference precision versus filter response

The three bounded clipper probes support 64×/128× convergence independently of
Float clipping arithmetic. They do not establish an ideal or full-chain oracle.

`run.py` adapts the existing reference003 mechanism with three explicit modes:
existing Float clipping and final Float rounding; Float clipping with double
output retained; and an independently expressed double shifted/scaled tanh with
double output retained. All modes keep identical F64 interpolation/decimation,
Float knee knots and Float phase-knee interpolation. The actual curve is linear
below knee, then sign(x) × [knee + (1−knee) × tanh((abs(x)−knee)/(1−knee))].
An explicit FMA preserves the curve's intended final combination. Finite fixtures
avoid nonfinite-policy ambiguity. No reusable infrastructure was introduced.

Complete 2048-frame stereo records include 128 startup frames and 512 tail
frames at 48 kHz: worker069's phase/DC stress, a deterministic two-tone fixture,
and signed impulses. Existing069 outputs replicate exactly at both factors
(zero unequal samples). Worker070's elapsed-clock result was reviewed but is
not incorporated: upstream timing remains outside this clipper projection.

All 15 arithmetic, rounding and same-filter convergence screens pass the
unchanged study thresholds. Worst Float versus double clipping RMS difference
is −165.74 dBFS; final output rounding alone reaches −156.85 dBFS. Float
64×/128× convergence is −139.37 to −153.31 dBFS RMS; double convergence is
−139.35 to −153.31 dBFS RMS. Retaining double clipping therefore does not
remove the measured rate-dependent discrepancy in these cases. The metrics
consume retained doubles without a Float output cast.

A separately declared filter-sensitivity negative control changes cutoff from
.49 to .45 at fixed support128/factor64, preserving analytical 128-frame
latency. All three comparisons fail: RMS differences −48.86, −48.81 and
−35.80 dBFS. This separates filter-response sensitivity from much smaller
arithmetic differences; it does not recommend that cutoff or quantify an
absolute filter error. No alignment, gain fit, normalization or trimming occurs.

The double expression still uses platform `std::tanh`, not arbitrary precision.
FIR design and arithmetic remain shared, so convergence cannot prove passband,
phase or alias correctness independently. Rapid knee fixtures are stress tests,
not a claim of reachable smoothed Color. There is no compressor/full-plugin,
all-rate, CPU, listening, MPC or production-readiness result.

Run `run.py` using resources.json's Python. `result.json` retains commands,
metrics, all three negative failures and hashes. Dense raw arrays and compiled
artifacts remain in `/private/tmp/fatstack-r3-075`; no audio or timing was made.
