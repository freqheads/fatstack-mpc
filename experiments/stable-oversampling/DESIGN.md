# Follow-up: adaptation with a selected quality ceiling

Design handoff received at the end of this native qualification: the user's
objective is consistently high quality with lower CPU when the actual signal
and processing permit it. Preserve the selected factor as a **maximum**, rather
than replacing it with an unconstrained Auto setting. This is a proposal to
carry into subsequent implementation; the final interface and every minimum
factor choice have not been accepted as a finished product design.

A proposed interface is an Adaptive toggle alongside the factor selector:

| State | Intended behavior |
| --- | --- |
| Adaptive off | Run the chosen factor continuously. |
| Adaptive on | Treat the chosen factor as the ceiling; reduce only within validated fidelity gates. |

Conservative initial factor sets to validate:

| Ceiling | Candidate factors | Detection |
| --- | --- | --- |
| 1× | 1× | Disabled. |
| 2× | 2× | Disabled; no cheaper oversampled factor in this initial policy. |
| 4× | 2× / 4× | Conservative reductions and immediate safety promotion to 4×. |
| 8× | 2× / 4× / 8× | Conservative reductions and safety promotion within the ceiling. |

The present code implements neither this toggle nor these ceilings. Its opt-in
study flag interprets any nonzero parameter-4 request as the earlier 2×/8× Auto
prototype. Do not mistake that internal experiment convention for the new UI or
ship it as compatibility behavior. The present certificate does not choose 4×;
that decision needs a separate validation panel.

## Compatibility and quality target

Preserve existing saved projects' fixed-factor behavior and automation mapping;
adaptation must be opt-in for those projects. Do not renumber the existing
oversampling parameter or silently reinterpret a saved fixed request as Auto.
An eventual added toggle needs explicit state/version migration tests.

Each adaptive ceiling must be tested against the **fixed result at that ceiling**.
A 4× ceiling cannot promise 8× quality, and safety promotions must never exceed
the chosen maximum. Preserve stable reported/measured latency, bounded handover,
fast safety promotions and slower reductions with hysteresis/hold time. Dropping
to 1× from oversampled operation removes resampling filters and changes response;
it needs separate proof and is excluded from the initial adaptive sets above.

The topology used for that reference must be explicit. Current native evidence
compares the limiter-island Auto prototype to fixed 8× **of the limiter-island
topology**, not to released full-core 8×. Existing projects use the released
graph, whose oversampled tone and dynamics can differ. A transparent adaptive
replacement for those existing fixed outputs has not been established. Keep
legacy graph behavior/versioning until migration and listening acceptance have
been decided; a same-numbered factor alone does not establish compatibility.

## Missing comparisons and acceptance

Current timing files compare prototype Auto with same-topology fixed 8× and
released full-core 8×. The Off file compares prototype Off with released 1×.
**Direct current-prototype Auto versus same-topology fixed 2× and fixed 4× CPU
pairs are missing.** Do not substitute timings from the old full-core topology.
Add those direct comparisons when evaluating the respective ceilings, using
identical signals, controls, reset/loop policy and callback sizes, and include
the controller, history replay and transitions in cost.

Retain per-ceiling fixed-reference fidelity scores, raw alternating CPU pairs,
actual selected-factor traces, rapid ceiling/toggle automation, saved-state
migration, silence/wake, host-rate/block changes and prospective holdouts.
The present 8×-reference native scenario medians range from 54.6% CPU reduction
to 0.8% overhead; they are workload-specific, not actual MPC measurements.

Before promotion, qualify actual ARM execution and callback deadlines, authorized
representative material and controlled listening. No source pin, release,
installation or restart is authorized by this design note.
