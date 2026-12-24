# Worker 025: local knee transition segments

The private DSP Lab iterator splits a stable local knee timeline into positive
finite constant runs and transition runs. Constant runs emit the exact endpoint;
all other intervals preserve the original double interpolation expression.
It has no persistent history metadata or ramp cache, distinguishing it from
workers 007 and 024. The actual compiled source is in
`/private/tmp/fatstack-r4-025/dsp-lab/src/dsp_lab/include/dsp_lab/`.

Both contraction-off and default compiler policies pass 1,713,600 exact phase
words, including 130,466 nonfinite words, 17 resets and 2,862 wrapped queries.
The probe executes 33,045 segments with 155,868 constant base-frame intervals.
Mixed steady spans, ramps, signed zero, subnormals, NaN payloads and infinities
remain in the complete tested timelines. Regrouping into Float arithmetic changes
51,879 words with contraction off and 45,205 with compiler defaults. That negative
count difference makes the scalar stdout comparison false; it is retained, not
interpreted as a cross-policy waveform failure or equality claim.

This is standalone timeline preservation, not a full plugin or clipper result.
The existing whole-render constant-positive fast clipper may remain cheaper;
segment scans and dispatch add work. No CPU, instructions, fidelity, listening,
MPC execution, wheel closure or complete-consumer equivalence is claimed.
No gain, latency, controller, state IDs, production source or shared checkout
was changed. Existing 8 kHz Color, 44.1 kHz startup and response limits remain.

Run `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/025/run.py`
from the repository root. The maintained DSP Lab `compare_programs` API owns
temporary compilation and cleanup; only scalar streams and hashes survive.
`LOCK.json` freezes the source and plan before compilation. The patch reconstructs
the private shared extension and contract. No jobs remain.
