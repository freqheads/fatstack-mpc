# Duplicate and unknown state IDs

The actual wrapped native SDK restore accepts all 12 tested duplicate/unknown-ID
states (six recipes, chunk indices 0 and 1). Duplicate Output entries resolve
in serialized order: −7 then −5 restores −5 dB; reversing them restores −7 dB.
An unknown entry before, after or between recognized entries is skipped. Replacing
the sole Output ID with an unknown ID leaves the pre-existing −3 dB Output
unchanged. Two unique-known-ID control restores correctly produce −7 dB.

All 2,453 proper byte prefixes of the seven states are rejected through the
public wrapped dispatcher and leave the sentinel Output unchanged. This is
framing rejection evidence, separate from semantic ID validation. It does not
establish that every control remains unchanged; this probe observes Output.

`probe.cpp` includes a private copy of the corrected CMSIS adaptive translation
unit and calls `AEffect::dispatcher(effSetChunk)` with the real
`fatstackSkinDispatcher`. Complete cases separately call `stageChunk` to record
framing acceptance. No audio callback is invoked. MPCP v2 plain/normalized
Output pairs are finite, mutually consistent and in range; these cases are
separate from worker 069's nonfinite/range negatives. Known/unique IDs are a
narrow test property, not a complete semantic validity policy. Unknown-ID
skipping can support forward compatibility; acceptance is not by itself a bug
or a recommendation to reject old states.

The bounded native build and probe passed with zero expectation failures.
No production source, shared checkout, pin, device, Git state, or prior result
was changed. No CPU clocks were used. State recipes and expectations are
Fatstack/SDK-specific; existing DSP Lab `provenance.sha256` and `write_json`
provide shared reporting, so no generic DSP Lab extension was required.

Run from the repository root with a fresh, nonexistent scratch stage:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/070/run.py
```

The runner refuses to reuse `/private/tmp/fatstack-r4-070`. The exact native
compiler argv is in `plan.json` and `result.json`; `plan.json` freezes source,
shared-header, SDK-header and object hashes before compilation. Input chunk
hashes and executable SHA-256 are in `result.json` (binary:
`bc4a2ffd17e0b2d7ce2ece431ae8b0181f9c0d673fbcf2e5347b0552580a608f`).
`observations.json` retains every recipe/readback and each truncation aggregate;
`run.log` contains native stdout and `build.log` contains compiler output.
Private copied source, chunk bytes and executable remain in the owned scratch
stage; rebuilding also requires the recorded SDK, CMSIS objects and source
baseline paths. No audio corpus exists.

Prior semantic evidence: round3 `agents/095/{README.md,result.json}` reports
accepted duplicate/unknown states for eight candidates; round4 worker 069
separately probes nonfinite pairs. This run newly verifies only the corrected
balanced CMSIS adaptive unit, native macOS, same-thread chunk restore/readback,
MPCP v2, chunk indices 0/1. It makes no malformed-state DSP safety, recovery,
concurrency, ARM/MPC, listening, fidelity, latency or CPU claim and changes no
production rejection policy. One exploratory source search used an absent SDK
glob and failed; the actual header was found before the successful build.
No jobs remain running.
