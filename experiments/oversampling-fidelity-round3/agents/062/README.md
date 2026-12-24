# Worker 062: actual SDK wet/dry response

This is a finite native SDK response diagnostic for BALANCED and current sparse050, each with its matched fixed build and adaptive build. It retains 192 complete stereo impulse cohorts and 96 adaptive/fixed comparisons at 44.1, 48 and 96 kHz, fixed selected factors 1/2/4/8, 128-frame callbacks and two control contexts. Frequency limits use the root's rate-scaled physical passband. No fitted gain, phase, delay, normalization or zero-input subtraction is used.

All 192 half-mix endpoint reconstruction checks pass the prospectively recorded 1e-6 peak arithmetic gate; maximum discrepancy is 9.313e-10. All 96 raw startup dry-versus-pure-32-frame-delay hypotheses fail the 1e-7 gate. The inherited constructor activates with Mix100; this adapter sets the requested Mix immediately afterward. Smoothing therefore remains in the raw startup record. These failures do not establish a new product defect. The known 44.1 kHz startup HP issue is unchanged. No no-op rate setter correction is applied.

The explicit secondary diagnostic places the impulse after half a second of silence in a fresh instance, with the original complete record retained. All 96 corresponding dry-delay tests pass, maximum peak error 3.818e-15. These results cannot replace the startup failures. Raw startup FFT ratios include autonomous startup output, so they are finite spectral ratios rather than a general linear-system transfer function.

Relative to each binary's measured 1x wet response, maximum observed wrapped passband phase difference is 0.085153 degrees. The full result also retains wet/dry phase and magnitude directly, including existing wet coloration. The largest adaptive-versus-own-fixed whole-record peak difference is 0.000276300. Impulse peaks alone do not establish phase or lookahead compliance. None of these numbers is an approved fidelity or audibility limit.

Run the command in build-command.json, then `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/062/run.py`. Dense records remain in `/private/tmp/fatstack-r3-062/records.npz`, with hashes in result.json. DSP Lab supplies provenance and disposable workspace APIs; the probe includes the established plugin ABI adapter. No shared infrastructure or production sources were changed.

This bounded probe does not cover hot nonlinear transients, automation, intermodulation, other callback sizes, total CPU, hardware execution or listening. Previous partition failures and other campaign gates remain unchanged.
