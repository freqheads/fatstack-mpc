# Worker 022: causal transparent-route decisions

The changed actual 027 runtime repairs all nine retained future-onset witnesses:
zero output differences before input onset, compared with two prior failures
and a 0.0102014 peak before onset minus 32. Decisions now update an 81-frame
maximum peak / minimum knee window once per current input frame, then render
that causal one-frame span. The window matches the old 80-past-plus-current
certificate without examining later frames in the callback. The selected
ceiling, hold, warm history and native delayed-32 route remain unchanged.

This is a limited repair, not acceptance. All 18 complete stereo cases were
rerun at fixed 37/128 and varying 1–127 callbacks. Six fixed-8 preservation
screens still fail. Four captured clipper-reference RMS improvements over 1x
are 0.35, 8.05, 6.01 and 2.68 dB with declared 96-frame reference padding;
raw results remain. This reference does not qualify upstream compressor aliases.
CommonCore wake/chunk behavior remains unchanged. No universal causality,
callback invariance, CPU, hearing or hardware claim is made. Single-frame FIR
calls could materially affect CPU, which is deliberately unmeasured.

The private generic DSP Lab window has an explicit finite-input contract,
allocation-free storage, reset behavior, patch and a 100000-frame brute-force
oracle (300000 exact peak/knee/decision checks). Actual SDK tests pass 21
assertions, 770 ceiling checks and 12288 exact released legacy automation words.
No installed shared tree, production source, pin or prior witness was modified.

Run from the repository using the resources.json Python interpreter:

```
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/022/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/022/verify.py
```

The second command adds the oracle and SDK evidence to result.json. Existing
study resources and CMSIS objects are prerequisites. Private binaries and dense
paired witnesses are under /private/tmp/fatstack-r3-022 and hashed in result.json.
