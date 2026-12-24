# Whole-chain reference recipe rejected

This experiment actually rendered the full compiled current wrapper, including
its upstream filters and compressor, at nominal 4×, 8×, 16× and 32× rates with
internal oversampling fixed to 1×. PLAN.json declared the reconstruction,
control/callback cadence and analytical delay before running the probe.

None of the three complete stereo convergence comparisons passed the existing
engineering screen. Analytically delayed RMS residuals were −32.19 dBFS (4→8),
−17.33 dBFS (8→16), and −14.24 dBFS (16→32). These values do not isolate aliasing.
The raw outputs and complete analytical padding outputs remain in the local
record archive. No gain, delay or normalization was fitted.

The concrete blocker is the unchanged core's processingRate clamp at 384 kHz.
An identical discrete input sequence rendered at requested 768 kHz and 1536 kHz
produced identical output in all 16,384 Float words. Those rates cannot represent
the intended distinct physical clock rates. The core source hash matches the
existing binary's build manifest. This does not attribute every convergence
failure to the clamp; failures already occur below the clamp.

The deliberate callback-cadence control produced 8,978 unequal words, but the
RMS metric floors at −240 dBFS: tiny callback-floor differences are not a useful
fidelity witness. This negative control is insensitive for the held-control
cohort and is explicitly retained as a limitation.

The declared FIR reconstruction has approximately ±0.00015 dB response over
0–20 kHz and maximum magnitude below −86.57 dB above 26 kHz; these are baseline
measurements, not approved sonic limits. Offline centering removes each FIR's
64-base-frame group delay. The wrapper delay model was declared as 32 high-rate
frames; raw results are primary beside a separately padded 32-base-frame model.
An unverified wrapper delay is another reason this is not a qualified oracle.

No reference or production mechanism was added. The recipe composes existing
DSP Lab signals, workspace, native renderer, provenance and comparison APIs with
SciPy's existing parameterized resampler. No generic shared patch is needed.
A future whole-chain oracle must explicitly implement the intended physical
control, coefficient and envelope clocks rather than raising the unchanged
wrapper's requested sample rate. This experiment does not establish fidelity
over 1×, listening acceptance, hardware performance or speed.

Run `run.py` using the interpreter recorded in result.json. Scalar metrics,
complete failures, commands and source/binary/input/dependency hashes are there.
Dense records are local at `/private/tmp/fatstack-r3-005/records.npz`.
