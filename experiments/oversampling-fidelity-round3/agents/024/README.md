# Worker 024: retain the bound, reject the cheap-controller claim

The original PLAN.json froze the 1e-4 absolute sample gate and conservative
sum-of-two-residual-envelope method before the first probe. That first 14-record
probe had zero violations and zero false-safe samples; estimated controller
work was453 products/base frame before a130-product selected2x render.

A subsequent analytical tightening uses the exact real-arithmetic even-phase
relation of the actual nested guardband taps. This changed mechanism was
exploratory after the first probe; the threshold was unchanged. It uses only
one residual-envelope decimation and reduces the operation estimate to323,
still453 including2x versus258 fixed4x. An extra deliberately extreme100000x
output-gain diagnostic was added to expose the ignore-gain negative control;
it is an explicit API stress witness, not a physical FATSTACK control setting.
All original probes remain in the final run. No frozen threshold was fitted.

Final16 channel records (8 stereo diagnostic profiles),50176 samples including
startup and full causal tails: zero envelope violations, zero false-safe
samples at1e-4,26770 certified samples. Dynamic knee/Color-like timelines,
near-knee/hot input, asymmetric stereo, onset, noise, silence and gain are
retained. These are clipper-level analytical model records, not full upstream
compressor or native plugin validation. Both nonlinear factors render only
for the validation oracle; neither is secretly counted as a saved runtime path.

Truncating history at64-frame boundaries gives false-safe samples, including
hot-two-tone error0.0356 at frame64 and onset error0.00468 at frame576.
Ignoring the declared output gain gives40 false-safe tail samples across the
stereo stress witness. Full failures/negative controls are in result.json;
complete dense input/control/envelope/error records are local and hashed.

Run from the repo root with the resources.json Python:

    /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/024/run.py

The shared proposal lives only at /private/tmp/fatstack-r3-024/dsp-lab.
The preserved dsp-lab.patch reconstructs its module and API/proof/contract docs
using `patch -p1` in a private DSP Lab stage. Existing installed DSP Lab
provenance.sha256 and audio_workspace APIs are used; no shared checkout,
production graph, pin, SDK, device or Git operation changed. No clocks, hearing,
speed, quality-over1x, floating-point theorem or production-readiness claim.
