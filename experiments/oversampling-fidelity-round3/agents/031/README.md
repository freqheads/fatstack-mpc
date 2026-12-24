# Postgain-aware safety probe

Run ` /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/031/run.py` from the repository root. Builds and generated complete records remain in `/private/tmp/fatstack-r3-031`. No timing is performed. The private rebuilds instrument the unchanged R2-001 unpruned and R2-026 pruned candidates, not a new routing implementation.

Thirty-six complete 72,013-frame stereo comparisons use four retained product workloads, selected 2/4/8x, 37-frame callbacks and the original Fatness/Color/Gain event. Configuration 0 keeps Output +12 dB, Auto Gain off and Mix 100%. Configuration 1 keeps +12 dB, Auto Gain on and Mix 50%. Configuration 2 changes Output -24/+12/0 dB, Auto Gain off/on and Mix 100/25/100% at callback boundaries. Source startup, events, silence and tails remain; no fitted alignment, gain, normalization or trimming is applied.

30/36 existing engineering screens pass. All six failures are configuration 0: quiet-to-hot and quiet-bass at every factor, RMS residual -67.79 to -68.54 dBFS. These event-bearing records are additional witnesses; the original R2-026 three Output +12 failures remain in result.json separately.

Actual delayed core gain is 1 throughout this wrapper because commonCore Output is set to 0 dB. User Output is downstream and reaches 3.9810717055. The largest observed Auto Gain compensation is 1, but its product-domain upper endpoint is 3.98107171; the wet multiplier can therefore reach about 15.8489 before any separate delayed-core gain. The two routes develop different Auto Gain state: maximum compensation difference 7.58424e-5 in this cohort. A route certificate cannot assume that shared controls imply identical gain histories.

For matching dry/mix/output histories, the observed real-arithmetic decomposition is

`abs(output_error) <= output * mix * (abs(auto_reference) * abs(wet_error) + abs(auto_reference-auto_candidate) * abs(wet_candidate))`.

With separate Float-output rounding allowance, it has zero violations in these records. This is an observed decomposition, not a prospective bound or runtime routing proof. In particular it measures the wet and Auto Gain errors after rendering. A predictive certificate still needs downstream feedback sensitivity or a conservative fallback, actual delayed gain at every applicable frame, history-aware smoothed Output extrema, and a complete Float MAC allowance as established by worker 019. The previous coefficient pruning bound cannot be promoted by multiplying it by Output alone. No CPU, quality-over-1x, hardware or listening conclusion follows.

Existing DSP Lab provenance, workspace, include and comparison APIs are reused; the plugin-specific instrumentation/controls remain local. No generic kernel or infrastructure was introduced, so no new shared-library proposal patch is needed.
