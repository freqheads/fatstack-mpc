# Test audio lifecycle

Audio files and dense sample arrays are local artifacts, not repository assets.
`python3 scripts/check_no_audio.py` checks tracked filenames and file headers;
the CI suite runs it. Global ignore patterns also cover common audio formats.

DSP unit tests synthesize short signals in memory. Procedural plugin checks
generate, render, and score a single probe at a time and retain scalar reports.
No full generated WAV corpus is needed for these checks. The existing
`compare.py generate` command is an explicit export for manual DAW measurements;
`--probe NAME` exports just one fixture.

For a test that needs files, use the standard-library-only scratch runner:

```sh
python3 scripts/audio_test.py -- /absolute/path/to/test --output '{audio_dir}/render.wav'
```

The command's working directory, TMPDIR, TMP, TEMP, and TEST_AUDIO_DIR all point
to a new owned temporary directory. Use absolute executable/input paths.
The directory is removed when the command finishes, fails, or receives graceful termination, before the next
case begins. Caller-owned input/reference recordings are never deleted.
Write any durable JSON report to an explicit path outside the scratch directory.

`python3 -m unittest discover -s tests -p test_audio_lifecycle.py` verifies cleanup
after success/failure and consecutive cases, preserved reports/inputs, and the
Git audio guard. Acquisition/export tools may intentionally retain licensed
local reference captures; ordinary tests do not create a persistent audio corpus.

Git history is preserved. Earlier commits may still contain a removed fixture.
