# Worker 027: transparent runtime linear path

Rejected in its current form. The actual privately built full plugin returns
the delayed native value for routes 4–6 and skips their FIR replay/render work.
The nonlinear route remains at the selected ceiling, with the existing
quarter-second hold, history certificate and immediate safety upshift.

Two of nine future-onset pairs change output 63 frames before the changed input
arrives. For block 128, onset 15039 first affects frame 14976; the maximum
difference before onset minus 32 is 0.0102014244. Whole-chunk safety decisions
select different native and filtered responses for earlier signal history.
An impulse peak at 32 does not qualify this switching policy.

The 18 complete stereo cases cover the four original workloads, 21.001 kHz
quiet input, HF-to-hot handover, silence/wake and retained startup/tails.
Each runs with fixed 37, fixed 128 and alternating 1–127 frame callbacks.
Six fullband/HF-to-hot fixed-8 preservation screens fail; those results remain
in the report and are not substituted for quality-over-1x evidence.

Independent captured clipper-projection results retain raw comparisons and
declared 96-frame analytical padding. The four original cases improve RMS error
over 1x by 0.35, 8.05, 6.01 and 2.68 dB, respectively, but that limited projection
does not qualify the upstream compressor or the failed runtime policy.

Run with the Python interpreter in resources.json:

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/027/run.py
```

`result.json` contains commands, hashes, complete metrics and failure records.
The private `/private/tmp/fatstack-r3-027/prefix-witnesses.npz` retains the actual
paired inputs/outputs with a report hash. No timing, hardware or listening claim.
The legacy source was preserved; this worker did not add a fresh legacy suite.
