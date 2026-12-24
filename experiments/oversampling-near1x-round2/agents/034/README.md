# Split-band nonlinear shortcut counterexample

Both nonlinear complete-record tests fail the unchanged preservation screens; the small linear control is exactly equal. With each component at amplitude0.6 below knee0.7, full-band clipping creates a 1001.953Hz intermodulation component at−33.03dBFS; independently clipped bands omit it (−187.93dBFS numerical floor). Ideal separation therefore does not make independent nonlinear evaluation equivalent. This is sound-specific topology failure, not evidence against all possible split-band algorithms that explicitly retain cross-band terms.

The frozen plan named nominal5k/9.5k probes; the implementation uses4998.046875/9498.046875Hz to obtain exact8192-frame Fourier bins. These actual frequencies and hashes are retained, with no tuning after output inspection. Primary records include stereo sign reversal, zero startup, attacks/releases and tails. Secondary periodic ideal-Fourier comparisons are independent of the product FIR, with64/128 convergence retained. They are not a startup or dynamic-knee oracle.

No new reusable component was needed: all generic APIs are existing DSP Lab; the thin C++ adapter is the Fatstack topology under test. No full-wrapper, product latency, CPU, hardware or listening claim. Run `run.py` using the experiment interpreter. Raw arrays and binary remain only under `/private/tmp/fatstack-r2-034`.
