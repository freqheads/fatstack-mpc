# Private DSP Lab diagnostic visitor proposal

The staged `inspectSignalState(V&& visitor)` passes a mutable Float32 reference
for each owned signal-state element. CMSIS visits all allocated `state_`,
including padding; polyphase FIR visits each phase and scratch; sparse events
visit pending outputs; bounded composition visits mirrored base/history,
linear FIR and pending events. Coefficients, counters, index/phase values and
policy sentinels are excluded. Thus an intentionally NaN configuration sentinel
is not confused with signal poisoning. Mirrored storage is counted twice.

Visitor order follows owned vector order and nested phase order. It allocates
no storage, changes no arithmetic, latency or reset policy, and requires the
caller to prevent concurrent processing. A read-only visitor preserves state;
a mutating visitor deliberately invalidates normal preconditions and is only a
diagnostic negative control. An exception propagates to the caller; no real-time
or exception guarantee is added. Instrumentation is private, inherited from055,
and is not a production public API. Patch includes exact staged changes.

Plugin-specific observer ingress counters and candidate checkpoints live only
in the copied plugin source and numeric probe. No reusable plugin-local DSP
framework is introduced. Generic visitors do not sanitize or promise finite
input/output: this experiment observes the existing boundary/reset behavior.
