# Second 100-worker Color investigation

All 100 numbered workers completed their tasks, running in waves of at most three alongside Root.

## Outcome

The first research checkpoint is merged and pushed on `main` at `629da144`. The integration brought in its nine report/evidence files while preserving the newer main DSP and UI. Main also passes the repository's tracked-audio check.

The second round has completed 102 candidate screens over 90 full audio cases each. All execute technically, and none passes the predeclared regression gate. The remaining Color discrepancy is **not fixed**. No experimental DSP was promoted or installed.

## Experiments

| Family | Candidate screens |
|---|---:|
| Block coefficient one-poles; normalized/raw storage, target/reset/output/cadence alternatives | 40 |
| Transformed Color control coordinates, gain coordinates, snapping and event clocks | 32 |
| Coupled normalized coefficient storage, target calculators and no-snap Color controls | 20 |
| Crossed coefficient/control/calculator histories | 2 |
| Successive-requested-target coefficient increments | 2 |
| Per-sample coefficient smoothing at rate 1/32 | 2 |
| Control-state sampling before the update or at the forecast ramp endpoint | 2 |
| One shared normalized Color control with coefficient storage | 2 |
| **Total** | **102** |

The initial 92 configurations were frozen before the new reference acquisition. Root executed 88 while workers 001/002 executed four pilots; numbered workers independently review the full results, with authorship recorded. Ten later candidates were informed by the new measurements and are training experiments. None is treated as a holdout success. Three workers plus Root run concurrently; 100 workers are scheduled in waves.

Every candidate renders the complete original 929,553-frame stereo timeline at 96 kHz, including startup, prime, parameter event, callback cuts and full tail. Rejected model PCM is not duplicated; complete raw hashes and metric dictionaries are retained. Five Colors, nine independent RIGHT histories and two known Gain scalars yield 90 cases per model. Seven windows and both channels are checked against frozen R3 and the rejected timing prototype. No peak/RMS regression or loss of previously exact checks is allowed; a strict R3 improvement is also required. Exact-word changes remain separately visible. Favorable stereo averages, selected Colors or late windows cannot rescue a failure.

## New evidence

**Filter order and coefficient closure.** A conditional second-order equation explains the held-stream data about as well as orders three/four: reference ARX4/ARX2 residual ratios are 0.999807–1.000032. Known second-order R3 controls improve about 35–37% under order four, showing how colored quantization residuals can mimic extra order. Constraining `b1=a1` preserves the reference fit; additionally forcing ideal DC/Nyquist coefficient closure worsens held residuals about 9–13 times at seven Colors. These equation fits use past reference samples as explanatory variables; their residuals are identification data, not outputs of an autonomous replacement plugin. This supports investigation of rounding and state realization. It does not identify private filter order, arithmetic or coefficients.

**Approach direction.** Twelve fresh conditions approach final Color 15%/25% from zero, just below or just above, using two independent RIGHT histories and quarter Gain. The original and latency-observer reference renders repeat exactly. The acquisition first passes 18 old C0 R3 controls, fresh native/actual-H2 word parity, quiet and channel-independence gates.

The reference late outputs differ after different initial Color histories. In the diagnostic interval 250–683 ms after the step, the C25 above/below RIGHT difference reaches about 3.914e-9 FS peak on probe00. C15 also differs, but its conditional closure pattern does not simply reverse sign with approach direction. These quiet tests constrain the model; their differences alone do not establish an audibility threshold, intended knob behavior, private coefficients, or a unique cause separate from audio-state rounding.

Before acquisition, all 92 frozen models rendered all 12 complete conditions: 1,104 autonomous timelines, with full raw hashes and direction/window/channel scores. Their numerical predictions were frozen and hashed. An erroneous qualitative label calling the joint controls “snapped” was corrected in a separate, pinned erratum before reference capture. Numerical predictions, sources and the original declaration remained unchanged. Interpretation uses both records.

**Timing.** All available public latency observations are zero, including 87,204 recorded observer queries. Audio comparisons use original sample indices and parameter-event positions. Coefficient-update timing experiments change parameter calculations; they do not align or shift recordings. Public latency observations do not certify every host's external transport timing.

## Why there is no DSP change

The fast 1/32 coefficient smoothers improve all C25 late comparisons, but worsen other Colors; some C75 stereo/LEFT improvements conceal RIGHT regressions. Crossed one-pole graphs predict the wrong C15-above pattern. Successive-requested-target accumulation produces excessive errors and, in some C15 endpoint states, negative DC Jury margins (unstable denominator endpoints) for its declared linear section. Finite bounded audio does not validate those unstable section endpoints. Control-read timing changes which directional endpoint matches while losing other matches.

Each family remains rejected. No measured coefficient tuple, Color lookup, per-record correction, fitted transport delay or partial-window result was used to create a production fix. The precise coefficient/control update trajectory remains unidentified.

## Evidence and limits

The complete study is retained locally at:

`/Users/cnolet/Documents/New project 2/FATSTACK-build/fatstack-mpc/measurements/refinement-v26-2026-12-18/hundred-agents-round2`

Key evidence includes the frozen catalog/source inventory, every numbered worker result, Root's 92-screen audit, worker100's independent metric/source audit and addenda, the guarded 096 acquisition receipts, 097 predictions and erratum, and the 001/017/098/099 follow-up reports. Conditional fitted coefficient files are diagnostic metadata and must not become runtime tables.

This round concentrates on the difficult 96 kHz cases. It does not certify every sample rate, oversampling setting, host or audio input. Full reference audio, commercial binaries, dense buffers and conditional coefficient tuples remain local. A compact checkpoint can preserve conclusions, attributed worker outcomes and evidence hashes without claiming to reproduce the full audio study independently.

The compact source archive contains one patch for each of the 102 screened models, relative to the exact frozen R3 source hash. Every patch was applied in an isolated temporary directory and reconstructed its screened source SHA256 exactly. The patches are rejected research evidence and are outside the product build.
