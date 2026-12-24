# Actual SDK state and factory lineage audit

All eight candidates, including the new `post_balanced` and `post_contiguous`
derivatives, pass the bounded native sequential state contract. This does not
qualify the candidates for promotion.

`run.py` recompiles the existing worker 060 actual SDK harness against each
candidate's actual `Fatstack.cpp`, using its recorded adaptive build settings.
It adds the literal released-plugin audio comparison from worker 059, all 17
released parameter IDs, every factory program's Output trim and lineage, and
four malformed FSAC markers. The original source trees and SDK are unchanged.
The new post-gain derivatives run first. The final run took no CPU measurements.

The eight executable runs cover 1,536 restore orderings, 2,664 rejected truncated
chunks and 73,816 explicit `check` calls. Each also executes the prior probe's
assertions: 12,288 stereo output words remain bit-exact to the actual released
plugin after its real legacy chunk and subsequent factor automation. Old chunks
select fixed full-core processing; FSAC v1 carries explicit adaptive/legacy
lineage. All seven factory programs retain live Output trim and current lineage.
MPCP versions 1/2, chunk indexes 0/1 and all four factors are exercised.

Independent malformed-control observations use the actual public `AEffect`
`effSetChunk` entrypoint with `fatstackSkinDispatcher`, including its FSAC
`stageChunk` prevalidation. They do not bypass the wrapper through a raw SDK
setter. These observations matter: all eight accept a
structurally valid chunk containing NaN Output, leaving the stored Output NaN.
They also accept an unknown parameter ID, an inconsistent out-of-range
normalised value, and duplicate Output IDs; the duplicate's last value wins.
These are retained semantic validation gaps, not rejected malformed framing,
and no subsequent processing of the NaN state was attempted. This result does
not infer a crash or establish safe DSP handling. Parent post-gain scheduling
checks do not replace these negatives. The unwrapped SDK partial-mutation
negative remains observable; the custom dispatcher rejects tested truncations
before controls mutate.

Parameter-only restoration carries no old-project identity: a fresh instance
stays adaptive and an existing legacy instance stays legacy. Compatibility for
old projects therefore depends on the host preserving chunks and the custom
dispatcher. No broad state redesign is proposed here.

Run with:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/095/run.py
```

`result.json`, `runs.json`, `commands.json` and `hashes.json` retain outcomes,
full executable stdout/stderr, compiler commands and current identities. Local
binaries, generated per-candidate harnesses and build logs are under
`/private/tmp/fatstack-r3-095`. Initial harness setup retained `-shared`, creating
a dylib rather than an executable; the runner removes both dylib flags in the
final runs. No product source changed. An initial one-second tool timeout was
also a setup interruption, not a candidate result.

These tests are macOS native, 48 kHz, 128-frame callbacks and same-thread
ordered host operations. They do not prove actual MPC project/preset reload,
concurrent restoration, hardware execution, sound quality, CPU cost or universal
sample equality. Runtime branches of recompiled adaptive units are exercised;
fixed/default package qualification is separate. Existing partition and
reference failures remain retained elsewhere.
