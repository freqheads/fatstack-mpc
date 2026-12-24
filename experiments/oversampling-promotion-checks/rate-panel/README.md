# Rate and Color-event reference checks

All 16 cases have word-exact released 1×/candidate 1×/fixed 1× observer anchors.
Against a converged conditional reference, the adaptive 8×-ceiling candidate
reduces whole-record RMS error versus released 1× in all 16. The cases are two
retained stress profiles, four rates and callbacks 128/511. They are not new
blind inputs, listening trials or independent real-world recordings.

| Profile | Rate | RMS error reduction range, dB | Reference check |
| --- | ---: | ---: | --- |
| Biased HF/polarity | 8 kHz | 2.489 | 32×→64× passes |
| Biased HF/polarity | 44.1 kHz | 1.653 | 32×→64× passes |
| Biased HF/polarity | 48 kHz | 1.631 | 32×→64× passes |
| Biased HF/polarity | 96 kHz | 1.785 | 32×→64× passes |
| Color/startup/tail | 8 kHz | 28.400 | 32×→64× passes |
| Color/startup/tail | 44.1 kHz | 14.601–17.589 | 128×→256× passes |
| Color/startup/tail | 48 kHz | 24.723 | 32×→64× passes |
| Color/startup/tail | 96 kHz | 28.815 | 32×→64× passes |

Every support 512→1024 check passes. The 44.1 kHz event reference initially fails
the 32×→64× peak gate. A prospective separate follow-up retains those failures,
reproduces the 64× reference exactly with independent SciPy, and passes both
64×→128× and 128×→256×. The 44.1 kHz gains above use reference 256×, not a claim
that the original lower-rate check passed.

These gains do not establish absence of audible artifacts, preservation of the
wanted passband, full-chain ideal quality or actual MPC performance. Existing
44.1 kHz response/startup limitations remain separate. The same reference policy,
engineering gates, candidate binaries and original complete inputs are retained;
only declared reference rate changes in the follow-up.

## Failed preparation and observer correction

The [first attempt](result.json) stops on a missing driver import after its first
cell renders; its [plan](PLAN.json) and [runner](run.py) remain. The [retry](retry-result.json)
completes all 16 cells but rejects every observer anchor. It did not produce
interpretable reference quality scores.

That observer compiled the optimized candidate core unchanged. With a limiter
observer present, the candidate intentionally replaces deferred legacy waveform
values above two activity thresholds with signed-one hotness proxies. Its
actual output is reconstructed downstream. Recording the proxy as audio was an
adapter error, not evidence that candidate output was saturated to signed one.
The mechanism originates in round 2's bounded-proxy experiment.

The [corrected observer](observer_retry.py) removes only that proxy in an isolated
reference core copy. The candidate libraries remain unchanged. Every complete
released/candidate 1× output must match its captured canonical waveform before
using its inputs/knees for a reference. All 48 such comparisons are word-exact.
This also tests the proxy's observable activity-state preservation on this
bounded cohort; it is not a universal proof for malformed/nonfinite states.

The [observer plan](observer-PLAN.json), [results](observer-result.json),
[higher-rate plan](highrate-PLAN.json), [runner](highrate.py),
[reference recipe](highrate_reference.py) and [higher-rate results](highrate-result.json)
retain hashes, controls/readbacks, actual nominal-grid/event callback schedules,
full-record scores and all previous failures. No CPU/device/listening work ran.
