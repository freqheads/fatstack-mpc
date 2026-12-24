# Worker 046: multistage halfband proposal

Implemented a real cascade of 2× interpolation stages followed by reversed decimation stages using DSP Lab's portable Float32 FIR kernels. Length allocations are 65; 49+33; 49+17+33 for 2×/4×/8×. Every pair has 32 base-frame analytical delay and 64-frame support. This changes execution topology rather than repeating sparse storage or symmetric accumulation.

The frozen Kaiser-beta8 plans pass the old isolated response gates only at 48 kHz/2×. At 44.1 kHz, 20 kHz pair losses are 0.782/1.939/1.995 dB, and first-image stop maxima are about −27.1/−19.5/−19.7 dB. At 48 kHz, 4×/8× lose 0.134/0.156 dB at 20 kHz with stop maxima around −42 dB. Five of six records fail; these are retained engineering gates, not approved hearing thresholds. No tuning followed these outputs.

The actual private-source C++ cascade matches an independently composed zero-insertion path on all 3,840 output words with contraction off. Compiler-default contraction gives 779 mismatches, retained as a numerical-policy failure. The shared compile harness's same-source equality proves deterministic scalar reports, not path equality. Original scalar streams and hashes remain in result.json.

Initial JSON serialization failed on NumPy int64 after successful captures; original sources, locks and scalar runs remain under attempt1 files. A reporting-only derivative uses maintained DSP Lab compile orchestration and serializes native integers. The first summary mistakenly said every response failed; attempt2-result.json preserves it and result.json explicitly corrects the 48 kHz 2× pass. No filter was changed or retuned.

Generic source/design/contracts reside in the actual private DSP Lab tree /private/tmp/fatstack-r4-046/dsp-lab; dsp-lab.patch reconstructs the additions. Agent files are retained snapshots. No production/shared checkout was changed. No actual CMSIS, nonlinearity, complete stereo wrapper, package/ARM, listening or CPU acceptance is claimed. The resampling-only pair does not apply the plugin postgain; its unconditional −0.1 dB behavior remains untouched and unqualified here. No generated audio was retained. No jobs remain.
