# Private lineage-lazy Fatstack wrapper

`prepareGraph(bool adaptive)` is Fatstack-specific graph composition, not a new generic runtime API. It requires valid `sampleRate` and positive `capacity`, prepares one graph once, and is called from initial SDK `prepare` or validated `effSetChunk` staging before SDK state/reset mutation. It may allocate and must never be called from `process`. Prepared inactive graphs remain owned by the wrapper, receive rate/capacity changes, and are destroyed normally. It introduces no parameter, state marker, arithmetic, latency or runtime dependency changes.

Existing private DSP Lab requested-allocation tracker and existing FIR/SIMD APIs are reused unchanged. The tracker measures C++ allocation requests, not total DRAM. No shared kernel change or DSP Lab patch is needed.

The host may defer initial `prepare` to its first callback as before. This prototype does not establish that every host invokes state loading on a non-audio thread. Hosts need lifecycle/thread guarantees before promotion.
