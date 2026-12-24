# Worker030: allpass IIR halfband counterexample

This is an intentional IIR response redesign, declared in PLAN.json before render. It is not a refactor of the selected FIR response and is not integrated into the SDK wrapper. The generic Float allpass/cascade mechanism, API contracts and behavioral tests are in a private DSP Lab proposal retained by dsp-lab.patch. The adapter owns the diagnostic coefficient recipe and topology. The coefficients are an explicit experimental recipe, not a qualified optimum or a shipped third-party implementation.

Run `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/030/run.py` from the repository. It reconstructs the private shared proposal, builds the native adapter and normal/sanitized shared contracts, and retains eight complete local input/output/reference/base records under `/private/tmp/fatstack-r2-030/`. The recipe and report hash those files. No CPU clocks are called.

All eight old same-factor preservation screens fail. The 2x DC delay after fixed integer padding is31.6367 frames; 4x is32.4551, with frequency-dependent group delay. Impulse peaks are32 and33 frames. The 2x linear 20kHz wet gain is−1.286dB, but mixing it50:50 with the intended32-frame dry path gives−19.84dB because of phase cancellation. At4x,18kHz50:50 gain is−9.20dB. Integer padding cannot repair this broadband phase mismatch. No fitted phase/delay/gain was used.

The explicitly secondary coherent stationary nonfundamental magnitude discrepancy versus003 long reference improves2.29dB at2x and3.73dB at4x relative to raw1x on one clipped20kHz tone. That phase-insensitive subwindow measure does not supersede the failed complete-record scores or establish pure alias energy reduction/character. The complete phase-sensitive waveform errors actually worsen relative to1x.

The independent reference itself has128-frame delay; only the declared96-frame product/reference padding is applied to those full scores. This does not claim the IIR candidate has constant32-frame delay. No wrapper state, adaptive ceiling, hardware, CPU or listening qualification is claimed. No promotion.
