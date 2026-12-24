# Worker 088: internal special-value checkpoints

Completed 42 bounded cases on actual BALANCED, contiguous, and
BALANCED-contiguous adaptive candidates, using their exact source, staged DSP
Lab headers, CMSIS Float32 objects, NEON definition, O2, contraction off and no
fast math. This is a native correctness probe; no CPU timing was performed.

The public SDK `processReplacing` path accepted Float32 subnormal, signed zero,
positive/negative maximum finite, NaN and positive/negative infinity events.
In all 21 public cases, the actual limiter observer received no nonfinite values
or finite values outside Float32 range; every inspected FIR/sparse/history
checkpoint remained finite. Public NaN/Inf events match the same wrapper with
zero events exactly in the retained event and tail comparisons. This is bounded
evidence of the real wrapper boundary, unlike direct invalid observer injection.
It does not inspect every upstream core state or prove all-input reachability.

Direct observer injection gives a different result. NaN, either infinity, and
Double maximum produce 34 nonfinite allocated FIR/scratch words immediately in
BALANCED, or 42 in either contiguous candidate; after 37 frames these are 62
and 68 respectively. Rate notification alone leaves these counts unchanged.
The Double-maximum event is finite in observer history but exceeds Float32 range
in two stored input values. No public Float32 input is equated to that event.
All inspected path/history state is finite after the 4096-frame tail and reset.
All returned event and tail outputs are finite. Counts include inactive paths
and padding, so they do not establish later audible influence. These negative
controls are retained as full checkpoint failures, not hidden by output checks.

All 21 direct-island resets match a fresh rate-matched island word-exactly.
All 21 public-wrapper reset comparisons fail strict equality by exactly two
words, identically across every special-value kind including benign controls:
BALANCED and BALANCED-contiguous differ at stereo frame 32 by approximately
2.25e-18; contiguous differs at frame 0 by approximately 9.51e-30. Full bit
patterns and values are in result.json. These are retained failures; their
cause is unlocalized and this probe does not propose a fix. No tolerance was
introduced. The fresh wrapper has a different lifecycle history from the
previously processed/reset wrapper, so this is not proof of special-value
poisoning. It prevents claiming universal fresh-wrapper reset equivalence.

Float32 subnormal and negative-zero classifications are retained at checkpoints
and outputs. A Float32 subnormal stored as a Double is a normal Double; the
visitor classifies at the actual storage type. The probe does not change the
host denormal mode or establish fenv/trap equivalence or signed-zero invariance.

Run from the campaign repository using:

```
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/088/run.py
```

Only worker088 and `/private/tmp/fatstack-r3-088` were written. All complete raw
inputs/outputs, binaries, build logs and JSONL are in that temporary stage and
hashed in result.json. Each direct case writes startup2048, event1, event36,
tail4096, recovered4096, fresh4096 frames (14373 stereo frames). Each wrapper
case writes paired subject/control startup2048, event1, event36, tail4096, then
subject recovery4096 and fresh4096 (20554 stereo frames). Cases follow probe.cpp
order. Input records contain stereo Float64 values in the same invocation order.

The initial launch used an insufficient command timeout and was terminated;
the next launch completed BALANCED but stopped selecting the contiguous build
command because that report also contains generic contract builds. The final
runner selects the actual adaptive plugin command by source path and definition.
All final builds/probes complete successfully. Round-three coordinator
NEXT_STEPS.md was absent; prior-round NEXT_STEPS.md was read instead.

See shared-contract.md for the private diagnostic visitor contract. This work
does not touch production, SDK, dependency pins, devices or previous records.
