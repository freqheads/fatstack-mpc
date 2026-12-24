# Private Fatstack physical-clock reference policy

This is plugin-specific topology/control composition, not a new generic DSP Lab API.

Inputs are finite original stereo Float32 records at 48 kHz, expanded by the declared SciPy FIR recipe to 384 or 768 kHz. Instances are fresh for each complete record, with Fatness 90, Color 70 and Gain +6 dB. The automation host event at 0.75 seconds changes these to 90, 95 and +12 dB. Wrapper internal oversampling is 1×; Auto Gain is off and Mix is fully wet under the existing host contract. Reported wrapper latency remains 32 high-rate frames.

The private compressor uses `smooth<double,fusedDecay>` with retention `pow(actual_native_compressor_retention,48000/rate)`. HP/control retention is the Float cast of the same power conversion anchored to the actual production 48 kHz HP coefficient. Native Float state/stagnation remains intentional. Color refresh/ramp and filter bias use 32×integer-ratio frames; active/sleep chunk membership uses at most 64×integer-ratio frames. Scratch is expanded to 2,048 frames; the declared domain uses at most 1,024. No process allocation or CPU property is tested.

Reset remains the copied core's reset. The 44.1 kHz constructor-ramp special case is excluded. State formats, UI and the public product contract are not modified. Raising rate is a reference-policy change and is not behavior-preserving extraction.

The current implementation fails convergence and MUST NOT be used as a qualified selector or quality oracle. Its raw and analytical scores, all failures, hashes and source differences are retained. No nonfinite input, arbitrary events, alternate callback sizes, ARM execution or listening acceptance is inferred.
