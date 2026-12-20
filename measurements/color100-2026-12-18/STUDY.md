# FATSTACK Color: 100-worker investigation

2026-12-18

The remaining Color mismatch is **not fixed**. All 100 numbered workers completed technically valid tasks. The final study contains 127 distinct model sources screened over the complete 90-condition transition corpus; none meets the predeclared channel/window regression gate. No experimental DSP was promoted, installed, or deployed.

## Execution and acceptance

The platform supports three concurrent workers in addition to Root. The requested 100 workers therefore ran in waves, not simultaneously. Tasks included model implementation, calibration, source review, numerical experiments, acquisition preparation, and independent review. Root pre-executed many frozen configurations while workers independently checked the sources, hashes, and complete results; those contributions are attributed in each worker result. Interrupted reviews were recovered. Worker 095's original curve-fitting preparation was never executed; its completed replacement task is the Gain/context diagnostic below.

Each narrow screen retains the original 929,553-frame stereo timeline at 96 kHz, including startup, prime, the Color event, callback cuts, and the complete tail. Five Colors, nine independent RIGHT histories, and two Gain scalars produce 90 conditions. Full, prefix, prime, transition, first 100 ms, late, and tail scores are evaluated separately for stereo, LEFT, and RIGHT.

Acceptance requires no peak/RMS regressions or loss of previously exact checks against both frozen R3 and the timing prototype, plus improvement against R3. Exact-word count changes are reported separately. A favorable combined stereo score, spectrum, or selected settled window cannot override a failed channel/window gate. No recordings were shifted, normalized, delay-fitted, DC-corrected, or trimmed.

The final Root audit recomputes every saved 21-check record gate and aggregate for all screens and verifies the union of their source/build/dependency pins. This audit checks retained results and provenance; it does not claim another fresh audio render. Worker 001 independently reviews the clock discriminator and audit logic.

## What was learned

| Question | Observation | Consequence |
|---|---|---|
| Is a callback reset the right Color timing model? | In six fresh conditions, an unchanged Gain or Fatness setter 17 samples after the Color step leaves every active reference output word unchanged. The callback-reset model predicts an active difference. | Reject unconditional callback rephasing for this measured case. Color-target-change clocks survive this discriminator but still fail other tests. |
| Could this be latency? | Fresh original and latency-observer reference captures repeat exactly, with zero reported latency at available queries. All scores compare original sample positions. | No intentional delay or alignment correction was added. This does not establish every host's external transport latency. |
| Is the low-Color residual mainly DC? | Across the training data, the residual follows the pole region. Median DC energy fractions are about 0.042% at Color 15% and 0.0068% at Color 25%. | A stationary DC correction is unsupported. |
| Is the broad EQ map the main remaining problem? | General map fits and target arithmetic alternatives fail complete waveform gates. High-Color witness diagnostics remain consistent with the inherited octave-bandwidth behavior. | A visually closer spectrum or fixed-Q replacement is insufficient. |
| Do coefficient/state details matter? | A conditional, measured C25 coefficient witness reduces one strong-case late peak error from about 0.11674 to 0.000377 FS and late RMS from 0.014806 to 0.00001578 FS. | Strong diagnostic evidence for coefficient/state precision as a target; **not a general runtime fix**. |
| Does a simple coefficient one-pole solve it? | Four layered control-plus-coefficient variants and two replacement-only variants all regress in all 72 nonzero-Color cases. | Reject those specific inherited-rate/reset families; this does not exclude every coefficient-history implementation. |
| Does Gain confound the settled weak Color tests? | Across all 108 matched quarter/eighth pairs, quarter Gain is exactly twice eighth Gain in prime, transition, first 100 ms, late, and tail, on both channels. All pairs differ somewhere during startup. | Separate startup Gain behavior from the settled Color residual. This weak-level diagnostic does not establish universal Gain linearity or equivalence. |

The measured coefficient witnesses are nonunique feasibility certificates under conditional upstream/Float-kernel assumptions. They are not recovered private coefficients. The large settled improvement does not pass full-waveform gates: all 45 witness replay waveforms still fail somewhere. No measured coefficient table, per-record correction, or witness-dependent runtime was shipped.

The complete no-op experiment tails are retained and do differ. The additional callback cut also changes the inherited HP callback-floor/sleep schedule; this confound was not subtracted. The diagnostic does not uniquely attribute every reference tail word to HP behavior.

## Additional evidence and limits

- Seven new training Colors add 126 complete conditions. Combined with the old corpus, there are 12 Colors including zero. These are training data, not a holdout or proof of private precision. All new H2/native and repeatability/latency admission gates passed.
- The broad timing investigation independently reproduces the archived R3 outputs and metrics over 946 existing cases. The old callback timing prototype changes 56 automation records and regresses somewhere in each; the large settled F100/C25 case remains unchanged. Target-change phase variants also retain broad failures. None is accepted by the new no-op experiment alone.
- All 192 direct LEFT comparisons across independent RIGHT histories are exact throughout every window in the Gain/context study. No channel-aggregated rescue is used.
- Equivalent target formulas can produce identical rounded metric dictionaries while differing in raw output words. Metrics alone do not establish sample identity.
- The 127 narrow screens concentrate on the difficult 96 kHz transition corpus. They do not certify all settings, rates, oversampling modes, hosts, or listening material. A successful model would still require the broader and prospective actual-host gates.

## Remaining target

The next useful experiment must explain coefficient generation, storage, update cadence, activation, and history together. A model needs to generate its state from reset using shared equations, reproduce both cold and silent-start observations, and pass complete waveform checks. Endpoint rounding bounds and matching one nonunique witness cannot substitute for that test. The present evidence does not justify a production algorithm change or a claim of sonic identity.

## Evidence locations

Local study root: `/Users/cnolet/Documents/New project 2/FATSTACK-build/fatstack-mpc/measurements/refinement-v25-2026-12-17/hundred-agents`.

- `LAUNCHES.json`, all `001/RESULT.json` through `100/RESULT.json`: worker inventory and attributed outcomes.
- `ROOT-SCREEN-AUDIT-FINAL.json`: complete screen index, source/result hashes, and recomputed gate outcomes.
- `093/`: new training acquisition and admission receipts.
- `096/` and `ROOT-CLOCK-ANALYSIS/`: no-op acquisition, full retained outputs, all scores, and causal limits.
- `091/`, `078/`, `097/`: conditional coefficient replay, invariant diagnostics, and DC/pole-region investigation.
- `095/`: full-timeline Gain/context and channel-independence checks.
- `100/RESULT-REPLACEMENT.json`: final replacement-only coefficient-smoothing follow-up.

Full reference audio, commercial plugin binaries, large PCM caches, and conditional coefficient tuples remain outside the small public research checkpoint. That checkpoint records conclusions, worker outcomes, and evidence hashes; it is not a standalone audio-reproduction package.
