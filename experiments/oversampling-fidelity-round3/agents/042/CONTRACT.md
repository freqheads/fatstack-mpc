# Partial same-factor composition and failed guard policy

This is a private experimental proposal, rejected for promotion. It uses existing DSP Lab CMSIS polyphase interpolation, Hermite clipping and the worker036 sparse event decimator. Generic BoundedSparseComposition accepts explicit newest-first decimation coefficients, fused base coefficients, factor, current input, interpolated samples, clipped samples and bound. The plugin-specific stage wrapper chooses guardband coefficients, g65 construction, knee interpolation and bound8. No lower factor is substituted.

configure allocates and resets. reset clears all histories, phase, pending contributions and work counters. process allocates nothing; caller owns pointer lengths, same-factor phase-zero alignment, finite ranges and coefficient consistency. Copies duplicate vectors, pending contributions, phase and counters, but midstream handover qualification was not completed. No implicit thread safety or latency compensation. Reconfiguration resets, rather than preserving signal state. Startup is zero state. Generic stage supports one channel; stereo records run two independent instances and mono-state sharing is disabled.

The candidate always updates clipped high-rate history and evaluates full ordered D only on unsafe frames. On safe frames it evaluates g65 plus true sparse residual D, with exact-zero omission only. The 2x wrapper keeps the actual existing CMSIS direct decimator. There is no shadow full D in 4x/8x candidate execution; the external reference library is run separately by the verifier.

## Falsified safety assumption

The guard examines the current base input and64 historical inputs. The inherited036 policy suppresses residual scatter throughout unsafe guard periods. This is insufficient: the guard may clear one frame after an omitted residual, leaving its future contributions absent. The complete original busy-transient capture exposes finite peak errors near5.10, vastly beyond simple Float regrouping. Continuous clipped-history maintenance makes unsafe-frame direct output available but does not reconstruct pending residual events when returning safe. 041's work counts therefore omit work necessary for a correct admission/drain policy and must not be treated as an implemented runtime cost certificate.

A future correction must explicitly preserve bounded residual events during fallback, replay missing history, or hold fallback until all omitted contributions expire, with accounting for that extra work. None is silently implemented here. Separate exact rounding failures also remain on quiet records. This artifact deliberately retains the failed policy and complete failure list.

## Scope

Actual CMSIS U, matching factor and Hermite knee reconstruction are composed in a limiter-stage wrapper only. Complete-plugin controls, Output gain/mix, legacy/default dispatch, factor transitions, live state handover, independent fidelity reference, hardware and CPU timing are outside this bounded partial artifact. Cold and repeated warm captured limiter records are not full-plugin warm-state qualification. MAC counters count U, g, scatter and unsafe D; all clip samples are reported. Detector scans, shifts, pending indexing/add/clear, copying, initialization coefficient convolution and upstream/output work remain unmeasured. No CPU claim follows from MAC counts.
