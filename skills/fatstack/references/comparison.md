# Comparison objectives

The goal is to make Fatstack sound very close to Sausage Fattener, with
inaudible differences as the user's perceptual objective. Exact numerical
matching is strong evidence for the particular conditions tested, not a
requirement to reproduce a reference instability or a proof covering all hosts.

Read `docs/RESEARCH.md`, `docs/COMPARISON.md` and `measurements/INDEX.md` before
proposing another experiment. Respect the actual plugin/source version and
rejected mechanisms in the linked reports. Do not repeat a failed graph under a
new name or count grid settings, retries, seeds or rerenders as new hypotheses.

## Evidence and claims

The final retained qualification records 285/285 complete native and 81/81 actual
Mac VST3 recordings sample-exact. The overlapping panels are not 366 independent
examples or a calculated percentage of sonic similarity. The extra saved
holdout panel is 26/27: a 384 kHz reference recording emits NaNs while Fatstack stays
finite. Its whole-record real peak/RMS is undefined and remains a failure.
Confirm these figures against the current records before using them in docs.

Raw desktop matching does not establish every MPC Mix/Auto Gain/oversampling
setting, Intel/ARM32 arithmetic, ARM reference equality or hardware CPU behavior.
The 1.1 MPC XL functional report is distinct from reference audio matching.
No controlled human listening study certifying universal indistinguishability
is recorded. “Very close sonically” is supported; “identical everywhere” is not.

For a simple visual, use a concise complete-record summary with the tested
counts and exception. Avoid dense waveforms, invented audibility percentages,
or charts that silently sum overlapping panels. Preserve the metric/figure
provenance and keep the caveat near the claim.

## Run a new experiment

Use DSP Lab for all reusable infrastructure: signals, host capture, audio I/O,
scratch storage, generic metrics and provenance. Keep normalized parameter
mapping, named cases, clocks/reset rules and acceptance policy in Fatstack.
The general historical `scripts/compare.py` adapter includes alignment diagnostics;
do not silently use its aligned residual as the raw whole-record score.

Before new reference acquisition, freeze the hypothesis/source, inputs,
parameters/events, rates/blocks, reset/history and acceptance criteria. Use a
licensed local reference through approved audio interfaces. Keep reused
screening/regression data separate from genuinely prospective holdouts.

Compare complete original stereo output, including startup, events, silence,
wakes and tails. Primary scores use no fitted gain/delay, alignment,
normalization, DC removal, or selected-sample omission. Record exact Float words
(including signed zero), raw peak/RMS and finite/nonfinite counts. Preserve all
failures; conditional stage fits and finite-only diagnostics remain secondary.
Treat the MPC wrapper's declared 32-frame delay as a documented contract, not a
fitted correction; raw desktop latency is zero in the retained qualification.

Heuristic spectral/envelope/stereo proxies are not hearing thresholds. If
listening is requested, keep randomized concealed trials and optional listening-
only level matching separate from primary audio. Never fill in responses or
assume a lack of user feedback is a successful listening result.

Record findings, retained regressions, source/input/artifact hashes and coverage
in a dated report. Update `measurements/studies.json` and run
`python scripts/index_research.py`. Preserve old numerical evidence and chronology.
Do not commit audio, dense sample arrays or vendor binaries; historical local
paths/hashes do not establish that a capture survived cleanup.
