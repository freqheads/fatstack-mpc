# Nonfinite state restore negative controls

The actual wrapped SDK restore accepts all 30 structurally valid semantic-invalid
Output/Gain cases in this bounded probe. All 48 chunks pass framing; all 18
finite in-range controls restore successfully. Four invalid cases leave a
nonfinite parameter readback. Finite readback on other invalid cases can reflect
SDK clamping or its choice of the normalized word; acceptance alone does not
mean the invalid number survives unchanged.

The probe copies the corrected post-balanced source and private DSP Lab headers,
compiles the actual adaptive translation unit, and calls the public wrapped
`effSetChunk` dispatcher. It never calls audio processing. Eight value classes
are applied to plain only, normalized only and both words for Output and Gain.
The explicit finite/range pair expectation is an independent test expectation,
not a proposed state parser or production rejection policy. It deliberately
makes no claim about plain/normalized consistency or valid legacy compatibility.
No generic validator extension is proposed and no production files changed.

Run from the repository with a fresh absent `/private/tmp/fatstack-r4-069`:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/069/run.py
```

`plan.json` freezes source/object/header hashes and commands before compile;
`observations.json` retains each scalar outcome and exact readback bits.
`result.json` records totals, binary hash, limitations and setup failures.
`build.log` retains linker deployment-target warnings. Prior semantic failure:
round3 worker095 README/result. This is native restore/readback evidence only;
no audio, CPU timing, hardware, crash/recovery or fidelity evidence is claimed.
The native executable exited; no jobs remain.
