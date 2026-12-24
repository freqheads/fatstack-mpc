031: 2x full-curve first-order ADAA

Run `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/031/run.py` from repository root. It reconstructs the private DSP Lab header, compiles the isolated native adapter and normal/sanitized contracts, then writes scalar results and local raw arrays. No CPU clocks.

The new primitive is the continuous analytic integral of the actual scaled tanh shape, distinct from prior residual-only ADAA. Its divided difference imposes a half high-rate sample (0.25 base frame at2x) delay and cosine droop even below the knee. It fails all5 original8x screens, worsens four full-record errors versus1x against003 long reference, and is rejected as a32-frame product replacement. Alternating input alone improves25.36dB; this is no overall quality claim.

Private DSP Lab API/docs/tests are reconstructed by dsp-lab.patch; full package/suite and consumer integration are pending. Original Float/FMA law differs from continuous primitive at rounding scale. No time-varying knee, wrapper, CPU, listening or hardware qualification.
