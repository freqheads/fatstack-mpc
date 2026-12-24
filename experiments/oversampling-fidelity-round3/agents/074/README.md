# Worker 074: attenuation negative controls

The synthetic desired-component gate rejects false alias wins. Folded energy
alone fails. Actual current-candidate results also show why reference latency
must be handled explicitly: raw complex spectral error can reward muting when
candidate and reference have different declared delays.

Run from the repository root:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/074/run.py
```

This is a FATSTACK-specific numerical test; no generic framework, production
implementation, dependency or processing policy was added. It reuses DSP Lab
RMS, provenance and disposable audio workspace APIs. No compilation, timing,
Git, network, audio playback, device operations or music generation occurred.

## Synthetic oracle

One complete second of stereo bin-centered numeric signals at 48 kHz has
specified desired components at 1/11/17 kHz, amplitudes .5/.2/.1, and specified
undesired components at 7/19 kHz, amplitudes .01/.02. Quadrature channels retain
phase information. The prospective diagnostic gate permits at most 1% complex
relative error in each desired component and no increase in alias-bin power.
This is a test threshold, not a product or audibility threshold.

| Control | Alias power change | Largest desired relative error | Joint result |
| --- | ---: | ---: | --- |
| Gain multiplied by .5 | -6.0206 dB | 0.5 | Reject |
| Frequencies >=8 kHz multiplied by .1 | -6.8194 dB | 0.9 | Reject |
| Mute | Zero alias energy | 1.0 | Reject |
| Only alias components multiplied by .1 | -20 dB | <5e-16 | Accept |

Thus attenuation wins an alias-only ranking while it fails desired-component
preservation. Full-record RMS error increases from .0158114 to .1938105,
.1424851 and .3872983 for the three false wins. The genuine alias-only
improvement reduces it to .00158114. No gain or delay is fitted.

## Current candidate artifacts

The study reuses complete original stereo records from the coordinator's
`final-reference` corpus: BALANCED adaptive ceiling 8x and its existing
independent captured-clipper projection, for quiet bass, busy transients,
quiet-to-hot and silence/wake. It preserves all 72,013 or 201,613 frames,
including original startup/events/tails. It hashes the actual candidate binary,
input archive and derived raw archive; it does not rerender that binary.

Each complete output receives the same three negative controls. Raw results
are kept separately from the predeclared analytical 96-frame offset needed by
the existing 128-frame reference versus 32-frame candidate. This adds padding,
never trims or fits records. HF attenuation is a noncausal FFT diagnostic
negative control, not an implementable proposed production filter.

All 12 analytically aligned controls increase complete-record RMS or desired
4–16 kHz complex spectral error. Half-gain RMS error increases by factors
4072.0, 8.99, 10.14 and 1945.5; HF-loss factors are 6.35, 9.11, 6.34 and 9.05.

The raw delay-mismatched metrics **fail to reject 11 of 12 controls**. Raw mute
RMS errors look 11.6–30.1% lower, despite deleting the entire desired signal.
Those are retained metric failures, not evidence of better output. The result
status is `completed_with_failures` to keep this explicit. The initial pass is
also preserved in `first-pass-result.json`.

After observing that failure, an additional desired-band magnitude-error
diagnostic was added and is clearly reported separately. It rejects all 12
controls in both raw and analytical alignment. It does not replace phase or
latency gates: magnitude-only comparison would miss phase defects. Ratios can
be enormous when the baseline magnitude error is tiny; absolute errors are
also retained in result.json. No original threshold was relaxed.

## Limits and artifacts

The projection retains captured upstream aliases and differs in cutoff/support;
it is not a whole-chain alias oracle. Actual high-band output power is labeled
as a proxy, never identified as alias-only energy. Desired-band error includes
all differences against that qualified reference. These tests establish metric
discrimination, not general candidate fidelity, speed, audibility, hardware
behavior or production readiness.

`result.json` retains all 32 actual metric rows, five synthetic cases, eleven
raw failures and hashes. Dense arrays stay at
`/private/tmp/fatstack-r3-074/records.npz`; `run.py` reproduces them from the
existing coordinator artifacts. `plan.json` records the original diagnostic
contract. No unchanged rejected processing topology was rerun or renamed.
