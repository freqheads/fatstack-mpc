# Worker 035: fresh near-Nyquist AM and biased cases

Frozen `plan.json` and input hashes preceded rendering. Four 48kHz asymmetric stereo cases use a 22687.5Hz carrier with new phase, level, bias and 1371.09375Hz AM configurations. Full 8192-frame startup/activity/zero-tail records are in `/private/tmp/fatstack-r3-035/records.npz`; complete scalar comparisons and selection traces are in `result.json`. No old 22k render was relabelled as a new algorithm.

All four captured 1x reconstructions are word-exact and 64/128 reference convergence screens pass. Actual knee-crossing counts are 0, 2145, 0, 3. The last intended noncrossing case is therefore invalid as a noncrossing premise. All 24 candidate-versus-reference comparisons fail the unchanged complete-record engineering screen; that retains the guardband response limitation, not an alias-exclusive conclusion. Desired lowband and folded-bin projections are descriptive secondary metrics.

Every adaptive output is word-exact to its own fixed factor. All actual traces remain at the selected factor, with zero switches. No lower-factor safety certificate is exercised by the engine cohort. This is a coverage limitation, not a controller success or failure.

`certificate.py` separately applies worker 024's existing staged generic envelope to actual captured stereo inputs with constant knee and unity gain. The Float64 analytical model, including full FIR tails, yields no bound violations or false-safe samples; 55440 of 66048 model samples certify a 1e-4 engineering threshold. This does not validate compiled Float32 decisions or reduce 024's already unfavorable product-count cost. Worker 025's synthetic interpolation geometry does not qualify for these actual filters and is not reused.

Run `run.py` then `certificate.py` using the DSP Lab PYTHONPATH and interpreter recorded in result.json. No timing, hardware, listening, production, pin, SDK or shared checkout changes. The original 2048-frame upstream zero tail is retained without claiming complete IIR settling.
