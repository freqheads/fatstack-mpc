# Worker 055: bounded native nonfinite recovery

The exact current balanced and sparse050 sources are copied privately and compiled
with their actual CMSIS Float32 objects, NEON definition, O2 and contraction off.
No arithmetic is changed. The test enters the limiter observer boundary directly;
it does not establish that the complete wrapper can deliver invalid observer data.

At each of 44.1 and 96 kHz following 48 kHz startup, the probe injects NaN, infinity,
or deliberate NaN into every allocated float of the 8x left down-FIR storage.
Checkpoints count nonfinite FIR/scratch and sparse state after injection, rate
notification, 4096 frames and explicit reset. History is counted separately.
Complete interleaved stereo outputs retain startup, event, tail, reset recovery,
and fresh rate-matched reference for every case, with no alignment or trimming.
Each case contains (2048 + 37 + 4096 + 4096 + 4096) stereo float32 frames, in that
order; outputs.bin concatenates rate 44100 then 96000, kind NaN/Inf/poison.

All 12 resets clear inspected state and match fresh output word-exactly. NaN/Inf
observer injection gives finite output immediately while 80 balanced / 86 sparse
storage words are nonfinite. Rate notification does not clear those words; finite
input eventually clears them in this cohort. The synthetic poison control leaves
224 balanced / 776 sparse nonfinite words after the tail while returned tail is
finite. This includes allocated scratch/padding and inactive kernels: it is not
proof those words affect subsequent output. Sparse050's poisoned down path is
unused in that route. This is an intentional negative control for the incorrect
inference "finite output proves all allocated internal state is finite."

The 32-frame delay is a source-declared product/island contract, not measured by
this probe. Route is read from actual state. Queues and the upstream commonCore
are outside the checkpoints; no complete-wrapper, fenv/trap, timing, listening,
MPC or universal recovery assertion follows. No recovery fix is proposed.

Run with the pinned campaign Python: `python agents/055/run.py` from this campaign.
