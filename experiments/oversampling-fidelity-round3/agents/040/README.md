# Worker 040: hybrid interpolation falsification

The new two-stage 2x then 4x interpolator (57/33 taps) retains the current
257-tap direct guardband decimator exactly. Composite interpolation support is
257 high-rate taps and analytical total delay is 32 base frames.

Rejected: individual stage stopbands pass, but transition overlap leaves the
composite image stop at -63.93 dB against the prospectively frozen -75 dB gate.
No post-result coefficient tuning was attempted. The independent phase-sum
and old 24 kHz/44.1 kHz full-band gates also retain failures. Hot-tone gains do
not erase worse linear, transient and high-frequency complete-record errors.

Dense polyphase resampling arithmetic is 123 up + 257 down = 380 MAC per base
frame/channel versus 257 + 257 = 514 direct. The 8x nonlinear path remains;
these counts do not establish runtime speed. Stage buffers require 2 and 8
values per input frame, plus callback output if not in-place and full FIR tails.

Run the exact command in result.json. Offline Float64 only; no full consumer,
Float32/FMA, CPU, hardware or listening qualification. Generic API, docs and
contracts are in the private staged DSP Lab tree and dsp-lab.patch.
