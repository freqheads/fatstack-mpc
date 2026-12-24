# Worker 093: frozen CPU inputs and untimed screens

Both corrected post-gain candidates retain failures on two new inputs. Of 112
full-record comparisons, 88 pass the unchanged engineering screen and 24 fail.
Every selected 1x comparison is word exact (28/28). No clocks were measured.

| Frozen input | Input schedule inside active interval | Passing screens |
| --- | --- | ---: |
| sustained_quiet | Low-amplitude, independently generated stereo | 4/16 |
| sustained_hot | Continuously driven stereo | 16/16 |
| fast_half_duty | 127 hot frames in each 254-frame period | 16/16 |
| fast_sparse_duty | 63 hot frames in each 1008-frame period | 16/16 |
| long_half_duty | 8192 hot frames in each 16384-frame period | 16/16 |
| replay_islands | 1, 31, 127, 511, 128-frame bursts after quiet histories | 4/16 |
| silence_wake | Silence, hot interval, silence | 16/16 |

Each input contains 65549 stereo Float32 frames at 48 kHz, with 1536 leading
zeros and 8192 trailing zeros. Channels use independent seeded noise, low and
high frequency engineering tones. This is synthetic test material, not music.
All controls remain [Fatness 65, Color 60, Gain 0 dB]; the retained host also
sets Auto Gain off, Mix 100%, and Output 0 dB. No automation is enabled. The
128/511-frame blocks both retain a partial final callback. These inputs supplement
the original workloads; they do not replace or erase them.

Both post_balanced and post_contiguous fail sustained_quiet and replay_islands
at each 2x/4x/8x ceiling and each callback size. Worst residual RMS is
-55.88664 dBFS, peak -43.29204 dBFS, and 10 ms RMS -54.00844 dBFS. The full
failures and all original thresholds remain in result.json and the raw report.
The quiet case contains deliberately substantial high-frequency content despite
its low amplitude; it should not be interpreted as a quiet-bass duplicate.
These screens compare each adaptive output against its own fixed ceiling,
without alignment, fitting, trimming, or normalization. They do not establish
improvement over 1x, audibility, or a hardware result. Hot stress outputs can
exceed full scale; those samples are retained.

For post_balanced at 8x/128, replay_islands reports four actual switches, 128
replayed frames, and two safety upshifts. The selected/actual_mode_frames arrays
still report all frames at 8x; these counters do not certify physical work.
Sustained quiet reports no actual switches; sustained hot and the three duty
cohorts each report one. Input duty must not be substituted for execution duty.

Import `recipes.py` and call `workload(name, 48000)` to reproduce the exact input
bytes and controls. PLAN.json freezes input hashes, binary and complete staged
source manifests, shared dependency metadata, host identity, original build
commands, and validation/setup boundaries before any outputs. The build commands
retain contraction-off/no-fast-math study settings; another compiler policy is
outside this screen. Shared DSP Lab signals, provenance, metrics, host transport
and disposable audio workspaces are reused; no new generic infrastructure was
introduced. Dense inputs and full raw scalar/trace records remain under
`/private/tmp/fatstack-r3-093`, with hashes in PLAN.json and result.json.

The validation run used fresh instances and complete cold records. Proposed CPU
pairs must use identical inputs, controls, callbacks, repetition, and setup
schedules against released1x and the current candidate's own fixed1/2/4/8.
Loading/setup is excluded; detection, history, replay, fades and complete output
processing must count. Repeated-clip wrap seams and warmed state require separate
validation by the coordinator's warm-schedule task. This worker does not certify
that schedule, nor launch the benchmark driver.

The initial invocation was terminated by a one-second command timeout after
preflight but before any raw output. Its runner is preserved as
frozen-initial-runner.py. `run.py --resume-frozen-preflight` verifies the original
input/source/binary/control/block/ceiling identities and preserves PLAN.json;
the executed runner hash is retained. A fresh run requires a new output location
instead of overwriting frozen records.
