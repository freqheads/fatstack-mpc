# Worker 020: physical 20 kHz feasibility frontier

The bounded linear-program experiment keeps 32 base frames total linear-phase
FIR delay. Its prospective engineering target is individual up/down passband
error at most 0.005 dB through physical 20 kHz, stopband at most −75 dB starting
at `fs − 20 kHz`, and paired passband error at most 0.01 dB. These are study
criteria, not approved listening thresholds. No production filter is changed.

At 48 kHz all nine allocations pass their individual and paired targets.
At 44.1 kHz none pass. Balanced 16+16 gives approximately 0.050–0.052 dB paired
ripple; moving delay to 12+20 or 20+12 worsens paired ripple to 0.100–0.103 dB.
Even a 20-frame individual stage misses both targets. The LP minimizes the
largest normalized passband/stopband error, rather than tuning window settings.
At 44.1 kHz a 16-frame stage's numerical sampled optimum is roughly five times
the permitted normalized error. Since any 32-frame pair has a stage with at
most 16 frames, this is evidence against meeting both *individual* targets in
this symmetric FIR family. It is not a formally certified continuous-frequency
infeasibility theorem or a claim against arbitrary filters. All solver calls
succeeded; no solver failure is used as impossibility evidence.

LP constraints use 769 points per band; separate Float32-tap checks use 16,385
points per band. Paired transfer sums every interpolation/decimation folded
image and removes only the analytically declared 32-frame phase. The 24 kHz
stop and base-Nyquist gains remain in each individual row. Fullband flatness
has not been substituted for the declared physical 20 kHz domain. Existing
077/old24k failures are untouched.

Run `run.py` with the resources.json Python environment. Its private generic
module is under `/private/tmp/fatstack-r3-020/dsp-lab/src/dsp_lab/` and can be
reconstructed using `private-dsp-lab.patch` in a private DSP Lab stage. This
research API has no runtime code, host processing, state, reset or allocations
contract. It allocates offline matrices and returns quantized coefficients;
Float64 frequency analysis is not actual Float32 execution. Its explicit
arguments are delay in high-rate samples, rate in Hz, physical band edges,
linear pass/stop errors and grid size. Input finite values, integer positive
delay, `0 < pass < stop < rate/2` and positive tolerances are required. Unity DC
is imposed before quantization. Solver failure returns no coefficients and
must remain inconclusive. No production/shared checkout, CPU timing, device,
listening or music operation was performed.
