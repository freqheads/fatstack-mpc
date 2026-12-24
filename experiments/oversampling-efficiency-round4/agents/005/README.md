# Worker 005: selected-ceiling interpolation bound

The concrete ceiling-selection derivative is retained in `fatstack.patch`; the generic phase-bound helper was implemented and compiled from an actual copied private DSP Lab source tree. `dsp-lab.patch` reproduces its header and contract.

All three corrected guardband factors have exactly the same maximum phase L1 bound: **2.3046439200825262**. Their nested coefficient subsets retain the same dominant half phase. Consequently this mechanism provides **no less conservative permit** with these actual coefficients. It is negative optimization evidence, not a CPU improvement.

Both contraction-off and native compiler-default standalone probes checked 72,000 window decisions across biased HF, alternating polarity, sparse impulses, quiet signals, biased near-Nyquist signals and DC, with knee drops. Both produced zero changed classifications, zero mathematical triangle-bound violations, zero unsafe permits and two expected invalid-plan exceptions. Observed maximum output/window-peak ratio was 1.3252307925613911.

The direct double convolution validates the mathematical coefficient bound, not actual CMSIS accumulation roundoff. The original 0.98 policy margin is retained and is not a formal floating-point proof. No whole-plugin capture, CPU timing, actual MPC execution, listening, or fidelity-over-1x claim is made. The 8 kHz Color and 44.1 kHz startup/passband failures remain. No production or shared checkout changed. There are no active jobs.
