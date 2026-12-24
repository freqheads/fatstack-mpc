# Worker055: indicator adapter boundary

No new generic mechanism was needed. The adapter composes pinned DSP Lab
`band_energy_db(audio, sample_rate, edges, nperseg, noverlap, power_floor)`,
`signals`, `provenance`, existing score adapter and private001 Float FIR APIs.
The coefficient formula and knee interpolation are Fatstack-specific policy.

`render(x,k,y,residual,n,f)` accepts contiguous Float mono arrays with n inputs
and knees in normalized amplitude units. Caller owns n output and n*f residual
slots. It allocates/prepares a fresh FIR per call, resets its history, interpolates
knee metadata using the established16-frame delay and evaluates production
Float/FMA softClip. Current experiment uses f=8. Output group delay32. `base`
evaluates the same production curve before explicit32-frame analytical padding.
This offline complete-record ABI is not an allocation-free process callback.

Input indicator: summed STFT energy above9600Hz divided by all band energy,
all channels and windows retained; input-safe means ratio<.001. Residual
indicator: maximum STFT band energy from24000 to192000Hz at384kHz; residual-safe
means less than−70dB. Segment sizes1024/8192,50% overlap, power floor1e−30.
These are exploratory policies, not certified error or hearing thresholds.
STFT boundary extension is SciPy's existing shared API behavior. No fitted
alignment, gain, normalizing or sample removal occurs in waveform scores.

The native adapter performs upsampling, production tanh, subtraction and
8x decimation. Offline STFT adds substantial work and lookahead. A future CPU
adapter must include all of that plus controller/history/replay/transitions;
this record does not provide a runnable integrated cheap SDK controller.

A first invalid max-window input ratio gave0.5 on zero-energy windows due to
identical positive floors in both bands. Its complete report is retained in
`floor-negative-control.json`. Whole-record energy aggregation was declared in
PLAN before rerender, matching the prior global-energy question.
