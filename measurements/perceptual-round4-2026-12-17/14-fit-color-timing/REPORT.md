# 14 — Independent Color timing physical fit retains baseline

The prospective nine-point grid selected **mF=1, mG=1**, retaining the exact original source. No Color timing change is proposed. Every nonbaseline grid point increased the declared training objective.

The sole adjustable mechanism was independent frequency/gain time decay: `float(pow(double(controlDecay), mF))` and `float(pow(double(controlDecay), mG))`, with exactly one Float cast each. An explicit multiplier-equals-one bypass preserved the original float. The original `smoothFloat` FMA, target laws, other controls, 32-frame coefficient interpolation, gain/compressor shortwake helpers and wrapper remained unchanged. The adjustable native graph at (1,1) reproduced every training golden bit exactly. Selected source is the original c655 SHA256 `c655edd3a7a0c4687ef8408e7b8e6c51e4543b8b76605ec5af94f9e021452be6`; selected H1 patch is empty.

This is a prospective physical parameter fit. Prior experiment tables from all three rounds were reviewed, including power/log Color smoothing, sleep clock, knob-before-Hz and off-rate control decay. Their historical failures remain unchanged. No fitted output gain, alignment, normalization, trimming, per-setting tables, proprietary inspection, Git operation or product source change occurred.

[PROTOCOL.json](PROTOCOL.json) freezes the 3×3 grid mF,mG∈{.9,1,1.1}, nine-evaluation budget, equal-weight mean shared-proxy training objective and baseline-first tie rule. [FROZEN-BEFORE-FIT.json](FROZEN-BEFORE-FIT.json) froze the fitter, adjustable source/bridge, protocol, split, metric, baseline, SDK headers, all159 inputs/references/goldens and shared runner before training predictions or losses. Training used the **11 non-silent 48k event histories**, all active, listed exactly in [TRAIN.json](TRAIN.json). All statics and all44.1/96k cases were held in the remaining **148 known validation records** (130 active). [SELECTED-BEFORE-VALIDATION.json](SELECTED-BEFORE-VALIDATION.json) froze one constant source before validation; no tuning followed. These are known data, not fresh independent validation.

| mF | mG | Training mean proxy loss (dB heuristic) |
|---:|---:|---:|
| 1 | 1 | 0.01804387779 |
| .9 | .9 | 0.02238652172 |
| .9 | 1 | 0.02173381073 |
| .9 | 1.1 | 0.02266712256 |
| 1 | .9 | 0.02080173978 |
| 1 | 1.1 | 0.01993829438 |
| 1.1 | .9 | 0.02241745892 |
| 1.1 | 1 | 0.02108469005 |
| 1.1 | 1.1 | 0.02147185518 |

[FIT-EVALUATIONS.json](FIT-EVALUATIONS.json) preserves all nine points' per-record raw RMS/peak and shared spectral/envelope/interaural features, including all losses. Only selected source was evaluated on held records. Strict native adjustable graph and independently compiled selected H0/H1 used `-O3 -fno-fast-math -ffp-contract=off -fno-associative-math`; exact build commands/logs/library hashes are in `fit-build/BUILD.json` and `trial/BUILD.json`.

Actual selected-source **159-record** evaluation reproduced all **159 H0 goldens exactly**; all H0/H1 outputs were finite and H1 matched H0 byte for byte on159/159. Raw RMS improvements/regressions: **0/0**; peak regressions: **0**; ≤1e-6FS peak passes **53→53**, no lost passes. Full untrimmed raw results are in [trial/RESULTS.json](trial/RESULTS.json); every shared-proxy feature is in [trial/PERCEPTUAL.json](trial/PERCEPTUAL.json). All selected raw/proxy regressions are empty; [ALL-REGRESSIONS.json](ALL-REGRESSIONS.json) also explicitly preserves losses from every unselected training point.

Pooled loss was unchanged **0.01907666129→0.01907666129** over141 active records. Known validation loss was unchanged **0.01916405066→0.01916405066** over130 active records. [SPLIT-SUMMARY.json](SPLIT-SUMMARY.json) contains every split. The historical strict runner says `REJECT_OR_NO_BENEFIT`; the prospective shared screen says `NO_PROXY_PROMOTION`, with no material improvement or guard failure. The training fit itself selected baseline; a raw-gate veto did not cause this result.

Full lossless stereo arrays remain as compressed `.npy.gz` files under `trial/audio/H0` and `trial/audio/H1`, linked to the content-addressed shared audio store. Native sources, patch, frozen records/protocol/builds and retained outputs are under [trial](trial). [VERIFIED-FREEZES.json](VERIFIED-FREEZES.json) confirms all frozen hashes and selected source remained unchanged. `run.py` reproduces only in a fresh owned folder; the runner prevents overwriting frozen trials. `summarize.py` derives post-selection summaries from retained results.

This bounded grid does not establish global optimality. No fresh capture, wrapper/MPC-device/CPU integration check, product adoption or human listening result is claimed. The screening proxy cannot certify inaudibility; blinded human ABX remains required for that claim.
