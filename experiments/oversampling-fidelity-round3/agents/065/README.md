# Worker 065: selected routes versus executed paths

Run `python3 experiments/oversampling-fidelity-round3/agents/065/run.py`.
Only private copies of the actual BALANCED and sparse050 candidate source are
modified. Four correctness binaries execute the same 52,408-frame deterministic
asymmetric limiter-input record, at 48 kHz in one-frame captures. Trace counters
sit outside paths, so resets and mono state copies cannot erase counts.

Both instrumented outputs are byte-identical to their uninstrumented candidate:
419,264 bytes each. No above-ceiling execution occurs in this schedule. The
8x-to-2x cap decrease happens with 463 fade frames remaining and immediately
stops 8x work, including replay: the subsequent event runs 128 live 2x frames
and 64 replay 2x frames. The 1x event executes no path/FIR work.

Selected counters demonstrably do not measure physical work. BALANCED cold
quiet reports 128 selected 8x-bucket frames, but executes zero FIR calls and
256 delayed native scalar evaluations. In sparse050's 128-frame fade event,
selected telemetry reports 128 frames while actual paths render 177 live base
frames plus 64 replay frames. The latter includes the fused linear path and
simultaneously fading nonlinear path. BALANCED's comparable fade evaluates the
native branch alongside its 8x FIR. Sparse050's quiet branch remains a base-rate
fused FIR associated with its ceiling, rather than BALANCED's no-FIR branch.

Timeline counts encode `[warm, factor, kind, sample_count]`. Kind 0 counts actual
Path::render base frames, kind 1 interpolation FIR input frames, kind 2 direct
decimator high-rate input samples, kind 3 fused FIR input frames, and kind 4
native delayed output scalar evaluations. Counts aggregate actual call input
sizes; they are not operation estimates or CPU measurements. Sparse composition
internal multiply/event work is outside this bounded audit and remains worker
092's task. Zero counts are omitted. Preparing/configuring all factors is never
counted as audio execution.

This is actual candidate limiter-island execution, bypassing upstream compressor
and SDK dispatch, not a full-plugin output-quality or hardware claim. A single
rate and callback do not establish universal ceiling safety. The complete event
calendar, commands, hashes, failures and private artifact paths are retained in
result.json. No production source, shared dependency tree, pins or device changed.
