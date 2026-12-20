# Comparing Fatstack with Sausage Fattener

Fatstack is very close sonically to Sausage Fattener; see the
[measured results and remaining limits](RESEARCH.md). This guide explains how
to make a new comparison without confusing level, timing or version changes
with a DSP improvement.

## Prepare the comparison

Install your licensed reference plugin locally. Build the
[desktop validator and FatstackRender host](../desktop/README.md), then install
the [pinned experiment tools](DSP_LAB.md). Record both plugin versions and binary
hashes, source commit, sample rate, block size and reset/state history.

Use a fresh directory for each experiment. Match input samples and render
boundaries, disable DAW dithering and normalization, and keep the Fatstack Output
at unity when comparing the raw core. Test the MPC wrapper's Mix, Auto Gain,
Output, oversampling and declared latency separately.

The reference's public controls are normalized. Its IDs are `0` = `Fattness`
(the vendor's spelling), `1` = `Color`, `2` = `Gain`. Factory Gain is 0.5;
do not infer calibrated reference dB labels from that value. Record normalized
requests and the exact candidate mapping.

## Render a fixed plan

Generate only the probes needed for the hypothesis:

```sh
python scripts/compare.py generate /absolute/study/input --probe noise
build-mac/FatstackRender_artefacts/Release/FatstackRender --plugin /absolute/SausageFattener.vst3 --list
```

For example, save this plan as `plan.json`:

```json
{"cases":[{"name":"F50_C25","parameters":{"0":0.5,"1":0.25,"2":0.5}}]}
```

Render reference and candidate into separate directories, with plans matching
each plugin's IDs and intended physical settings:

```sh
build-mac/FatstackRender_artefacts/Release/FatstackRender   --plugin /absolute/SausageFattener.vst3   --input /absolute/study/input --output /absolute/study/reference   --plan /absolute/study/plan.json --sample-rate 44100 --block-size 128
```

The host supports normalized control events at zero-based frame positions and
splits callbacks at those boundaries. This is callback scheduling coverage,
not a claim of VST3 intra-block parameter-queue behavior. Check fresh-instance
reference repeats before attributing a difference to Fatstack.

## Score complete recordings

For primary matching results, compare every original Float word on both
channels, including startup, events, silence and tails. Record word differences,
raw peak/RMS error and nonfinite sample counts. Keep signed zero when reporting
bit-exactness. If a reference is nonfinite, whole-record real peak/RMS is
undefined; retain the failure instead of replacing it with a finite-only pass.

The general `scripts/compare.py compare` command includes cross-correlation
alignment diagnostics. Its aligned residual must not be reported as the raw
whole-record exactness metric. Fitted gain/delay, settled windows and spectral
features can aid diagnosis, but remain separate from unmodified primary scores.
The final campaign's [per-record JSON](../measurements/binary100-refinement-2026-12-18/NATIVE285.json)
shows the raw reporting format.

## Decide what improved

Declare the hypothesis, dataset and acceptance rule before inspecting new
reference results. Separate known screening cases from new prospective inputs;
do not count parameter-grid settings or retries as distinct ideas. Record all
regressions and retain rejected source patches. Conditional stage predictions
are useful evidence but do not establish complete-plugin matching from reset.

Listening is a separate assessment: use comfortable levels, concealed identities,
randomized trials and explicitly declared level matching. Objective proxy
scores are not validated hearing thresholds. Store responses only when a person
actually supplies them.

Keep procedural test audio in [temporary storage](TEST-AUDIO.md). Commit reports,
plans, patches and hashes, then add the campaign to the [research archive](../measurements/README.md).
Older local hashes remain useful provenance even when cleanup has removed the
corresponding capture; do not label missing audio as a newly verified pass.
