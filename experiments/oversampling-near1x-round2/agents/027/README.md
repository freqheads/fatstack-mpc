# Worker027: unequal FIR allocation

Declared intentional filter redesign before rendering: interpolation support16 base frames and decimation48, versus current32+32. Both have32-frame group delay and cutoff.46. This is not preservation.

All18 old same-factor screens fail. At8×, clipped20k residual against the independent longer reference improves3.46dB overraw1× and two-tone21.00dB, but linear20k worsens34.46dB and transients3.14dB. Measured20k gain is−2.348dB versusold−1.166dB. The lowpass loss cannot be advertised as improved fidelity. No promotion.

Full original records retain startup/attacks/1024-sample tails, no fitting or normalization. Old32-delay scores are raw; longer128-delay reference scores declare96-frame zero padding. Six mono diagnostics duplicated for scoring are not independentstereo evidence. Reference convergence is retained.

Run `run.py`, then `qualify.py`, using the campaign Python. This reconstructs `/private/tmp/fatstack-r2-027/allocation.dylib`, private snapshot of existing shared FIR headers, raw local `.npz`, and hashes. No new reusable mechanism was added: unchanged DSP Lab FIR APIs and actual Float softClip are composed by the Fatstack-specific coefficient adapter. `contracts.cpp` passes ASAN/UBSAN with exact block32-versus-singleframe outputs and32-frame impulse peaks at2×/4×/8×.

This is an offline clipper adapter, not a full SDK callback, adaptive ceiling/state integration, CPU result, hardware result or listening acceptance. No SDK/pin/production/sharedcheckout edits.
