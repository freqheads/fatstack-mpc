# Warm callback adapter: repeatability is separate from preservation

The frozen BALANCED, contiguous and BALANCED-contiguous adaptive libraries each
repeat all output words and logical event records exactly in two independent
1500-callback captures, at both 128 and 511 frames. The actual coordinator host
runs its original three complete clips plus 64 callbacks first, with the parent
quiet-bass input and unchanged 30000..42000 hot interval. Complete measured
stereo outputs include the clip-wrap short callbacks; no fitting or trimming.
All six adaptive-versus-own-fixed8 engineering screens pass. Only contiguous is
word-equal to its fixed8 library. BALANCED and BALANCED-contiguous have retained
word-inequality witnesses in result.json (residual RMS about -98.49/-97.10 dBFS
at 128/511). Repeatable hashes do not erase these differences.

A private plugin observer negative control advances the exact same input cursor
without processing warmup. All six cold-aligned outputs differ from the actual
warm outputs; first-2048-frame maximum differences range from about .1163 to
1.3882. Warm-state identity matters. For BALANCED128 and BALANCED-contiguous128,
logical event totals nevertheless stay identical (6 switches, 192 logical replay
frames, 3 safety upshifts), so aggregate counters cannot certify output identity.
Cold-aligned is a state diagnostic, not a whole-original-startup preservation
record. Warmup output is deliberately not captured by the existing tail adapter.

Physical detector/history/FIR/tanh/fade work telemetry is unavailable through
FatstackIslandCounters. Its seven fields describe selected frames and logical
switch/replay/upshift counts. These are explicitly labeled logical; no physical
work estimate or speed prediction is inferred. Worker092 owns counter checks.
All runs set timed=0 and verify zero timing placeholders and timings_run=false;
no CPU clock or benchmark timing is requested. CPU, hardware, listening and
fidelity-over1x acceptance remain separate gates.

Run with `/private/tmp/fatstack-1.3-release-venv/bin/python` on `run.py`.
Result.json retains all 24 commands, binary/input/output hashes, event totals,
full numerical metrics and failures. Raw callback/trace records remain in
`/private/tmp/fatstack-r3-091`; disposable audio is deleted by DSP Lab
`audio_workspace`. Source/header hashes are in source-provenance.json. The
corrected initial harness errors are separately retained. No reusable mechanism
was added; the sole new C++ source is a FATSTACK-specific cold observer control.
The six original library identities remain untouched. Pending postfix root
libraries require fresh validation; these results do not transfer automatically.
