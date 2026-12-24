# Worker 067: desired component retention

Fresh frozen cases test actual BALANCED and 050 fixed/adaptive 2×/4×/8× libraries.
The five primary-domain cases use 48/96 kHz coherent low/midband pairs, different
levels, bias, phases and non-block-aligned onsets; a sixth 44.1 kHz case is only
a diagnostic. This does not repeat worker 078's 19–22 kHz / 1 kHz-difference set.

All 12 current fixed-1× outputs exactly reconstruct the rate-aware captured
upstream/core output with its declared 32-frame delay. All six complete-record
64×/128× reference convergence screens pass. The largest desired-component
64×/128× discrepancies are 0.000112 dB and 0.0000112 radians. Observed limiter
crossings, knee ranges, gain and finite premises are retained in result.json.
The observer uses prior 001 upstream source; exact current-1× reconstruction
is evidence for these records, not a proof for every adaptive upstream state.

| Check, excluding 44.1 kHz diagnostic | Passed / tested |
| --- | ---: |
| Strict complete-record analytical-delay reference screen | 0 / 60 |
| Desired frequency-bin amplitude and phase | 668 / 960 |
| Desired bins inside declared guardband passband | 668 / 936 |
| Harmonic/IMD bins without listed frequency collisions | 212 / 384 |

All 36 adaptive-versus-own-fixed screens pass, including the diagnostic rate.
Actual wrappers include cold startup, low pilot where declared, sudden hot
onset, silence and tails. Captured counters retain one safety upshift and 64
replayed frames; counters do not independently prove each transition sample or
all possible histories. These finite records do not erase existing 44.1 kHz
partition/domain failures or qualify that domain.

For the five 48/96 kHz records, complete-record analytical-delay RMS errors
improve 7.38–21.67 dB over current fixed 1×. That finite clipper-projection
improvement coexists with all strict reference-screen failures. A concrete
in-passband failure is upper_cold_hot, BALANCED adaptive 2×, right-channel
2250 Hz difference bin: +4.59905 dB / −0.645414 radians versus reference,
reference magnitude 0.000103264. Its reference 64×/128× differences are only
+0.0000509 dB / +0.00000712 radians. This is a desired output frequency-bin
measurement, not an isolated IMD component or audibility claim.

Desired and folded labels are separate in every test. Explicit collisions are
listed, including the 16.5 kHz desired harmonic / folded third-harmonic collision
in the upper 48 kHz case. No listed collision does not imply alias-exclusive
energy: the captured upstream processing and higher nonlinear orders remain.
DC and fundamentals are omitted from the harmonic/IMD-only supplemental tally.
The original gates and full failures are unchanged by these supplemental splits.

Run with the campaign interpreter:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/067/run.py
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/067/summarize.py
```

`plan.json` and `pre-output-hashes.json` precede retained output renders.
`result.json` contains commands, source/binary/input/shared-header hashes,
complete scalar metrics and all failures. Dense arrays remain under
`/private/tmp/fatstack-r3-067/records.npz` and are hashed; they are numeric probes,
not music. Existing DSP Lab signals, provenance, workspace, host and comparison
mechanisms are reused. No generic framework/API was introduced.

The reference is a longer support-128 / cutoff-.49 clipper projection, with
128-frame latency. Raw complete stereo scores and separately declared
96-frame candidate padding are both retained; nothing is fitted or normalized.
This is not a full-chain alias oracle, hearing test, CPU measurement, MPC result
or production qualification. No production, pin, device or shared checkout changed.
