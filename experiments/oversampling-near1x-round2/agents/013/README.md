# Worker013 local Taylor tanh
Run from repository root with the pinned experiment interpreter:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/013/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/013/bounds.py
```

The generic evaluator, API and test live in a private DSP Lab proposal (`dsp-lab.patch`); the thin Fatstack high-rate clip mapping is `candidate.patch`. Reuse worker001 shared Float FIR. No common core, legacy clipping, production checkout, pin or SDK changes. The adapter uses polynomial only on normalized magnitude<=.25, exact stdtanh fallback elsewhere. Wholecurve/domain bounds, negative controls, original stereo complete-record screens and explicit platform limits are in result.json and bound.json. This narrow-interval prototype is different from036 rational and038 table lookup; no CPU claim. Auto built, not rendered; static manual1/2/4/8 evaluated only.
