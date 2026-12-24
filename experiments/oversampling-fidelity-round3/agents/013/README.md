# Moment-constrained decimator experiment

At8x, keep worker008's257-tap phase-sum interpolator and replace only the257-tap decimator with a symmetric DC/moment2/moment4 constrained weighted least-squares fit. Combined linear-phase delay stays32 base frames.20k pass edge and28k stop edge are frozen engineering hypotheses, not product or listening specifications.

Run run.py, run_contracts.py, then transient.py using the Python in resources.json and single-thread BLAS environment. Private DSP Lab proposal is /private/tmp/fatstack-r3-013/dsp-lab; dsp-lab.patch contains its API/docs additions. Dense records remain in that temporary directory.

Quantized down-filter passband error is0.00988dB; actual pair error0.01913dB; stopband from28k is−96.97dB. Old24k stop criterion fails at−9.90dB. Six of18 burst-tone records worsen relative to1x against the longer clipper reference, including quiet80Hz and701Hz records despite exact F64 DC moments. Impulse records retain complete startup and tails with declared96-frame candidate and128-frame1x analytical padding. Raw unaligned metrics also remain.

This experiment does not establish improved whole-plugin fidelity or production suitability. Float32 coefficients use Float64 offline convolution; no runtime F32/FMA, CPU, hearing or device evidence is claimed. It retains the guardband/near-Nyquist failures rather than using DC flatness as a fidelity certificate.
