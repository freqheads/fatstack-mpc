# 04 — Global Color frequency-law physical fit: retain baseline

The declared ten-point search retained the original global physical constants, span **6680 Hz**, exponent **3.219**, with offset fixed at **40 Hz**. No source change is proposed. This is a null fit, not evidence that these constants are globally optimal or that the existing reference discrepancies are inaudible.

Only `40.f + span * fatstackMath::pow(float(color), exponent)` was adjustable. The float law, remaining Color/math, gain/compressor/short-wake behavior, UI/ranges/presets/1x and wrapper behavior remained as supplied. No output-gain, timing, normalization or per-setting table fitting occurred. Prior realization, bandwidth, Color smoothing and spectral experiments were reviewed from all three earlier experiment tables; their historical failed strict gates are unchanged.

Before native predictions or training losses, [FROZEN-BEFORE-FIT.json](FROZEN-BEFORE-FIT.json) froze the fitter/outer script, adjustable native graph, protocol, exact split, all inputs/reference/goldens, shared sources/metric and SDK headers. [PROTOCOL.json](PROTOCOL.json) declares a fixed 3×3 endpoint/midpoint grid over span [6400,6960], exponent [3.15,3.29], plus the explicit original baseline: ten evaluations, no adaptive follow-ups. The selection rule was minimum equal-weight mean shared perceptual loss over active training records, keeping baseline on ties or no strict improvement.

Training used all six current159 records at 48 kHz with Fatness=0, nonzero Color, and no events; five have active reference cells. Exact IDs are in [TRAIN.json](TRAIN.json). The other 153 current records plus 16 known sample-rate cases formed [known validation](KNOWN-VALIDATION.json), including other rates and histories. Known validation was evaluated only after [SELECTED-BEFORE-VALIDATION.json](SELECTED-BEFORE-VALIDATION.json) froze the constant source; no retuning followed.

| Span | Exponent | Training mean loss (dB heuristic) |
|---:|---:|---:|
| 6680 | 3.219 (baseline) | 0.0310707912 |
| 6400 | 3.15 | 0.0704395739 |
| 6400 | 3.22 | 0.0700324427 |
| 6400 | 3.29 | 0.0784600670 |
| 6680 | 3.15 | 0.0391817520 |
| 6680 | 3.22 | 0.0311815512 |
| 6680 | 3.29 | 0.0397186349 |
| 6960 | 3.15 | 0.0763610369 |
| 6960 | 3.22 | 0.0677651469 |
| 6960 | 3.29 | 0.0696893941 |

All per-record training raw RMS/peak and spectral/envelope/stereo metrics, including negatives, are retained in [FIT-EVALUATIONS.json](FIT-EVALUATIONS.json). Unselected points were not run on validation.

The private adjustable native graph compiled successfully with strict clang++ flags (`-O3 -fno-fast-math -ffp-contract=off -fno-associative-math`); baseline settings reproduced training goldens exactly. Its build command, log and dylib hash are in [fit-build/BUILD.json](fit-build/BUILD.json). Then the actual selected constant source [SELECTED.cpp](SELECTED.cpp), SHA256 `c655edd3a7a0c4687ef8408e7b8e6c51e4543b8b76605ec5af94f9e021452be6`, was compiled independently as H1 alongside native H0 by the shared runner. The final patch [trial/H1.patch](trial/H1.patch) is empty by design. Final strict commands/logs/library hashes and pre-build hashes are under [trial](trial).

| Evaluation set | Records / active | Mean loss H0 → H1 | ≤1e-6 peak passes H0 → H1 |
|---|---:|---:|---:|
| Current set | 159 / 141 | 0.0190766613 → same | 53 → 53 |
| Extra known rates | 16 / 16 | 0.0205362340 → same | 8 → 8 |
| Training subset | 6 / 5 | 0.0310707912 → same | 1 → 1 |
| Known validation | 169 / 152 | 0.0188357568 → same | 60 → 60 |

All **159 H0 golden arrays matched exactly**, all 175 H0/H1 arrays are finite, and selected H1 is byte-identical to H0 in all 175 records. Raw RMS improvements/regressions: **0/0**; peak regressions: **0**. No spectral/envelope/interaural proxy regressions or improvements occurred. Largest existing current159 raw reference error remains RMS 0.02348666035 FS and peak 0.20731866360 FS. [trial/RESULTS.json](trial/RESULTS.json) preserves every raw score; [trial/PERCEPTUAL.json](trial/PERCEPTUAL.json) preserves every shared-proxy feature and loss; [ALL-REGRESSIONS.json](ALL-REGRESSIONS.json) explicitly records the empty selected regression lists; [SPLIT-SUMMARY.json](SPLIT-SUMMARY.json) records split results.

The legacy strict runner decision remains `REJECT_OR_NO_BENEFIT` (no benefit), and the prospective shared screen is `NO_PROXY_PROMOTION`: pooled active-record loss is unchanged at 0.01922540755. The old strict failure policy was not used to veto a beneficial new fit; the training objective itself selected baseline. This bounded coarse grid does not rule out improvement between its points or outside these physical bounds.

All full stereo H0/H1 arrays are retained as `.npy.gz` files in `trial/audio/H0` and `trial/audio/H1`, hardlinked to the shared content-addressed audio store. [VERIFIED-FREEZES.json](VERIFIED-FREEZES.json) confirms frozen inputs/scripts/protocol/source hashes stayed unchanged. Reproduction: run `run.py` only in a fresh owned directory because the runner forbids overwriting frozen trials; `summarize.py` derives the split/regression summaries from retained outputs.

No fresh reference capture, listening result, wrapper/MPC-device/CPU validation or product adoption is claimed. The shared metric is a heuristic; blinded human ABX is required for an inaudibility claim. With no proposed source change, this experiment ends without promotion.
