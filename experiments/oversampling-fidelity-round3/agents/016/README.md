# Worker 016: bounded causal inverse correction

The completed 24-design pass rejects this mechanism under the frozen constraints.
At 20 kHz / 48 kHz, the old response needs at least 1.13042 inverse gain to reach
the 0.1 dB target. This already exceeds the strict 1.10 gain ceiling independently
of inverse length. The best tested 9-tap causal inverse retains the 32-frame peak
but leaves about 0.834 dB passband error and 0.0212 radians phase error.

Unlike worker 007, correction is a separate post-cascade FIR intended for both
routes rather than a replacement of the fused-only response. Complete finite
stereo impulse, step and 20 kHz witnesses include startup and tails; mixed half
dry/wet errors and ringing/headroom are retained in result.json. A symmetric
9-tap delay control costs another four frames and fails the 32-frame budget.

This is a falsification using Float32 coefficients reconstructed from the source
formula, with Float64 design/convolution. It does not claim compiled CMSIS,
new guardband integration, nonlinear/whole-plugin fidelity, CPU, hardware or
listening acceptance. No production or installed dependency changed.

Run with `/private/tmp/fatstack-1.3-release-venv/bin/python run.py` from this
directory. The private generic proposal and documentation are retained in
`/private/tmp/fatstack-r3-016/dsp-lab` and `dsp-lab.patch`. The source formula,
interpreter, shared provenance dependency, inputs and coefficient artifact have
SHA-256 records. All numeric work is finished; no heavy jobs remain.
