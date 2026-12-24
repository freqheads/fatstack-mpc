# Worker045: 2x/4x independent heldout residual certificate

Freeze before first render: native Float32 existing001 FIR interpolation/decimation and actual scaled Float/FMA tanh at knee0.7; output gain4; 48kHz; whole9216-frame records with first512 zero and final1024 zero. Eight new named diagnostics in run.py use analytic tones/chirp, biased HF, alternating ramps, pulses, DC steps, seeded burst450021, and hot-to-quiet tails. No output fitting or omission.

Test causal linear mismatch plus both full nonlinear residual envelope histories using unchanged040/001/pinned DSP Lab APIs. Budget0.001 peak is diagnostic, not user-approved hearing or CPU criterion. Both factors execute, so no CPU saving is established. Compare selected2x/4x record to fixed4x under unchanged engineering screens and retain always2/current-only negative controls. Distinct2/4 factor decision, same certificate family as044; not a new independent algorithm. No SDK/wrapper/state integration.
