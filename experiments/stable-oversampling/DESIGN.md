# Follow-up: adaptive ceilings with total CPU near 1×

The user's clarified primary objective is **better quality, character and overall
signal fidelity than 1×, while keeping actual total plugin CPU as close to 1×
as possible**. Saving CPU relative to fixed 8× alone does not establish success.
Detector, history management, transitions and occasional high-rate processing
all count. This is an optimization objective, not a promised performance result.
No particular CPU percentage or audibility threshold has been approved.

## Product behavior

Adaptation should be the default whenever oversampling is selected. **Do not add
a separate Adaptive toggle.** The earlier toggle suggestion was a recommendation
from the side discussion, not the user's preference, and is superseded.

| Selected value | Intended behavior |
| --- | --- |
| 1× | Base-rate processing. |
| 2× | Adaptive processing with a maximum of 2×. |
| 4× | Adaptive processing with a maximum of 4×. |
| 8× | Adaptive processing with a maximum of 8×. |

The selected factor is a ceiling, not a promise to run continuously at that
factor. Safety promotions must respect it. Resolve old-project compatibility
internally, preserving saved fixed-factor behavior and automation mappings
without assuming that another user-facing option is required. State/version
migration and fresh-instance behavior need explicit tests.

The present opt-in prototype implements neither these ceilings nor a finished
interface. Any nonzero parameter-4 request currently enables the earlier
conservative 2×/8× study controller. Do not ship that convention as the proposed
2×/4×/8× product behavior or silently reinterpret existing saved requests.

## Quality target and references

Establish an actual quality/fidelity improvement over 1×, not only preservation
of a same-topology fixed-8× output. Use a validated higher-quality reference to
assess aliasing and other errors. Analyze character separately and gather
controlled listening evidence; numerical reference closeness alone cannot
establish subjective improvement or universal inaudibility.

For each ceiling, also compare with its own fixed-factor result. A 4× ceiling
cannot promise 8× quality. Retain raw, unfitted complete-record measurements,
including startup, signal/control changes, transients, silence/wake and tails.
The previous numerical gates were engineering screens, not user-approved
hearing thresholds or final product acceptance criteria.

Current evidence compares a **limiter-only oversampling topology** with its own
fixed 8× result. Its filters, compressor and control clocks stay at host rate;
only the clipper is oversampled. It does not preserve the released full-core
2×/4×/8× algorithm, nor establish overall improvement over 1×. The generated MPC
core already permits 3.072 MHz; the older 384 kHz diagnosis was incorrect.
Keep the reference topology/version explicit and preserve legacy saved-project
behavior until the migration and quality implications have been validated.

## Processing factors to investigate

The current 2×/8× certificate is an initial conservative prototype, not a
commitment to 2× as the permanent minimum. Investigate cheaper processing paths
and lower factors when evidence shows they preserve the intended quality.

Dropping to 1× removes resampling filters and changes response. It is not assumed
transparent: validate bandwidth/phase, state handover, stable latency and
transient behavior before using it adaptively. Likewise, automatic 4× decisions
and lower ceilings need their own tests. Use fast safety promotions and cautious
reductions with hysteresis/hold time, without trading fidelity for a favorable
CPU number.

## Required comparisons and promotion evidence

Use the **same inputs, controls, block/rate, reset/warmup, loop policy and timing
method** for the complete current prototype versus:

- Current-topology fixed 1×, plus the released 1× implementation where relevant.
- Current-topology fixed 2× and fixed 4×.
- Current-topology fixed 8× and the validated higher-quality fidelity reference.

Include both low-risk and demanding/transient material, controller cost,
history/replay, transitions, timing distributions and callback tails. Retain
serial raw pairs and negative results. Any separate comparison to the released
full-core topology must be labeled as such.

Existing native files compare Auto with same-topology fixed 8× and released
full-core 8×. `cpu-off.json` compares **prototype Off**, not Auto-on, to released
1×. Direct Auto-on versus current fixed 1×/2×/4× comparisons are missing.
The reported 51–55% quiet-case savings versus fixed 8× therefore do not prove
that Auto is near 1× or that it improves fidelity over 1×.

Promotion requires both demonstrated improvement over 1× and meaningful CPU
reductions, including actual MPC execution before any hardware-performance
claim. Validate prospective holdouts, selected-factor traces, rapid ceiling
changes, saved-state migration, long silence/wake, rate/block changes,
authorized representative material and controlled listening. Current native
technical success alone is not product acceptance or permission to release,
install or restart anything.
