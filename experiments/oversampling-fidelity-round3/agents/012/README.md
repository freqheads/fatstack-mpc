# Worker 012: matched finite root-Nyquist pair

The frozen target is combined delta32 with individual passband/image limits,
not another allocation of unequal up/down taps. Twelve truncated/windowed RRC
seeds and three explicit combined-impulse least-squares designs were measured.
No candidate passes all four gates. Strong ISI weighting suppresses the linear
bypass error but sacrifices image rejection; the numerical optimization is not
a proof that a better finite design cannot exist.

The ranked diagnostic `polish_isi100` has 0.000205 dB passband error,
−46.277 dB maximum response from 28 kHz, and 6.952e−6 peak/5.029e−5 L1
combined impulse error. The old filter has 0.11216 peak combined impulse error.
All proposals fail the retained −75 dB stopband criterion starting at 24 kHz;
the selected matched pair is approximately −3.01 dB there. Its combined response
there is approximately −6.02 dB; full-band metrics remain in result.json.

Complete finite stereo startup, detuned tone events, silence and tails were
compared without fitting or trimming, at fixed knee .95. Both raw differences
and declared analytical padding are retained. The 1025/2049-tap clipper reference
has a cutoff at 24 kHz and its own convergence errors. One of 30 candidate
channel cases is worse than 1x by 0.000056 dB, far below that case's reference
convergence error; neither this small adverse result nor the improvements in
other cases establish audibility or complete-plugin fidelity. No dynamic knee,
compressor, streaming state transition, runtime Float32/FMA, CPU or hardware
qualification was performed.

Private records and pair: `/private/tmp/fatstack-r3-012/{records,pair}.npz`.
The `up` array in pair.npz is unit-DC; multiply by factor 8 for interpolation.
The source module lives at `/private/tmp/fatstack-r3-012/dsp-lab/src/dsp_lab/root_nyquist.py`.
The report includes source, interpreter, input and dependency hashes. No binaries
or dense arrays belong in the repository.

To reconstruct the private proposal, create a private DSP Lab copy at
`/private/tmp/fatstack-r3-012/dsp-lab`, apply `dsp-lab.patch` with `patch -p1`,
then run:

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/012/run.py
PYTHONPATH=/private/tmp/fatstack-r3-012/dsp-lab/src OPENBLAS_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python -m unittest discover -s /private/tmp/fatstack-r3-012/dsp-lab/tests -v
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/012/finalize.py
```

Targets were frozen before execution. Three polishing solves terminated at
20/18/58 function evaluations within their frozen 60-evaluation bounds. An
initial invocation had a mistakenly short one-second shell timeout; it was
terminated and then rerun unchanged to completion. This is not CPU timing data.
Only the new module's two behavioral tests were run; this minimal private stage
is not a complete DSP Lab distribution or an integrated consumer build.
