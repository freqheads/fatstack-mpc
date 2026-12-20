# Five-agent Fatstack matching experiments — round 2

**Result: a focused long-idle control-wake fix is implemented in an isolated review checkout.** The full-core replacement and four alternative DSP hypotheses retain their rejections. The focused fix preserves main's parameter ranges, scalar/audio calculations, UI, defaults and plugin identities.

Review branch: `codex/fatstack-idle-wake-round2`, checkout `/Users/cnolet/.codex/worktrees/fatstack-idle-wake-round2/fatstack-mpc`. The implementation changes only the raw source, generated MPC core and synchronization fingerprint. It does not install a plugin or publish a release.

## What improves

After at least one second of quiet, changing Fatness shortly before audio resumes could leave the old main core using a partially smoothed makeup/threshold state when its stage woke. The reference begins that expired stage at the current target. The fix records sleeping time and seeds Gain or makeup/threshold at its own expired stage's wake, then applies the normal current-sample smoothing. Ordinary active smoothing remains unchanged. No replay, fitted gain, latency, coefficient table or sample correction is added.

The fixed 114-record screen passes complete raw stereo peak/RMS nonregression with no pass losses; 112 complete outputs remain bitwise identical and two affected recordings improve. The Fatness-only witness RMS falls from about `.00426948` to `.00000108979 FS` (99.974% lower). All 68 records with no expired-stage reset remain bitwise identical; an integer-only diagnostic trace reproduces every complete candidate output.

A separately frozen fresh panel supplies 12 new conditions at 44.1/48/96 kHz. All six long-idle target recordings reduce complete peak and RMS error by **more than 99.996%**; all six continuous-input negative controls remain word-identical. Full-peak 1e-6 passes increase from 3/12 to 5/12. For example, fresh 48 kHz/Fatness50 peak/RMS changes from `.226963554 / .00586100842` to `5.96046e-8 / 4.89337e-9 FS`. This is a targeted numerical improvement, not a sonic-similarity percentage or whole-plugin match.

## Five independent agents

| Agent / experiment | Actual test | Outcome |
| --- | --- | --- |
| [Main core/backport](main-core/REPORT.md) | Main raw206 versus newer accepted H2 at matched physical controls; 114 complete records | Wholesale replacement retains tiny regressions and is rejected. A separately frozen [minimal wake-only successor](main-core/minimal-wake/REPORT.md) passes all 114 selection gates. |
| [Color math](color-math/REPORT.md) | Float32 angular/trigonometric nodes, retaining double RBJ normalization/state; six Color25/100 records | All six RMS errors worsen. Rejected. |
| [Dynamics law](dynamics-law/REPORT.md) | Float32 reciprocal threshold then double envelope multiplication; 107 records | 32/89 audio RMS regressions; broad means worsen at all three rates. Rejected. |
| [Sample rates](sample-rates/REPORT.md) | Nominal 20/30 Hz, Q2/3 Float high-pass fallback; 16 fresh reference records | All eight 88.2/192 kHz errors worsen; eight 48/96 kHz anchor outputs remain identical. Rejected. Agent also ran the separate successful [fresh wake validation](sample-rates/minimal-wake-fresh/REPORT.md). |
| [Stereo linking](stereo-link/REPORT.md) | Smooth each channel's envelope before shared maximum; 163 records | 88 RMS and 76 peak regressions, no RMS improvements. Rejected. Agent also independently [reviewed the wake patch](stereo-link/MINIMAL-WAKE-SOURCE-REVIEW.md) and measured [callback cost](stereo-link/minimal-wake-cpu/REPORT.md). |

Five agents ran in overlapping waves because only three workers plus the coordinator can be active at once. Existing first-round failures, V23/V24 research and reserved data remain untouched. No proprietary inspection occurred.

## Validation of the focused fix

- [Raw sanitizers and branch checks](main-core/minimal-wake/sanitizer): unchanged main model tests pass ASan/UBSan over 1,863,400 stress frames, plus 48 focused long-idle conditions through 384 kHz, mono/stereo and blocks31/128. The latter adds 9,564,792 finite/ceiling/in-place word comparisons.
- [Actual macOS VST3](integration/REPORT.md): fresh native ARM baseline and candidate builds both pass compatible scan/load/preset/state/mono/stereo/rate/block checks. Their actual outputs pass all 12 fresh-reference gates, including exact continuous controls and >99.996% target RMS improvement. No installation occurs.
- [MPC wrapper checks](main-core/minimal-wake/wrapper-checks/REPORT.md): all six unchanged synchronization/core-parity/features/AutoGain/skin/meter tests pass. Existing parity is exact over 2,293,095 comparisons. Twelve extra long-idle conditions match every raw word after the wrapper's declared 32-frame delay; this is internal parity, not alignment of primary reference scores. UI, all17 controls, defaults and version0.2.19 remain unchanged.
- [Actual SDK VST2 ABI callback timing](stereo-link/minimal-wake-cpu/REPORT.md): 44.1/48/96/192/384 kHz, blocks32/128, seven alternating paired repetitions. All1,120 candidate callbacks meet their actual frame/rate deadlines; all20 phase/rate/block headroom gates pass. This is an ARM Mac proxy, not MPC hardware scheduling evidence.
- [Coordinator full-metric audit](COORDINATOR-METRIC-AUDIT.json): all812 complete native outputs from the five initial screens recompute exactly.
- [Coordinator wake audit](COORDINATOR-WAKE-AUDIT.json): all390 known/fresh/actual wake-study outputs recompute exactly, with trace/no-reset/continuous controls verified.
- [Source audit](SOURCE-AUDIT.json): all258 inventoried source/document files in the three existing checkouts remain unchanged; changes are isolated in the new review checkout.

The 1,202 coordinator-rescored outputs include reused inputs, repeat models, silence and trace controls. They are not 1,202 independent audio conditions. Worker wrapper/CPU audits provide additional separately scoped evidence.

## Baselines, reproduction and limits

Main baseline is `9b04575f598d8b56d887125e2788493a07f0d0f9`, raw SHA `9c72481e63c43d46464f505d1c66c8c77d53a969e8f23e757bda0c4c999a6812`. The other mathematical experiments use separately validated H2 at `477e169d3e50e6c0e25e72000a6c676b5c121bb9`, raw SHA `677e45b706936d68c1b422796b3e2656cdaa491eb0a1277d6c6347b493c9e8d6`. They are intentionally distinct; old/current Gain ranges are matched in physical dB where compared.

The focused raw candidate is `bebedec73e662b133d753cf9fd158788d7734a311f5c66e1614b392fe77102dd`; generated core is `f3655dfe32dfcbfc1e411bf343805e6d0ef25ddc1b0c9b51ca91bab70e4e6c01`.

Native and actual JUCE outputs are not bitwise equal: unchanged adapter/compiler arithmetic yields observed differences up to 5.96046e-8 FS on this fresh panel. Both actual plugins are therefore compared directly with the reference; no gain or alignment fit is inserted. The stock compatibility validator has a stale `FATSTACK` assertion while unchanged main reports `Fatstack`; its initial baseline failure is retained. A separately frozen test-only continuation changes that expected display string and runs all remaining compatibility checks unchanged for both plugins. Production identity is unchanged.

All primary scores retain complete original stereo frames, startup, silence, events and tails with no fitted gain, normalization, alignment or trimming. Newly generated predictions are locked before corresponding fresh reference acquisition. Earlier excluded file-format loader failures and unchanged-source continuations remain documented.

The large remaining Color errors, other dynamics differences, short-silence behavior and off-anchor sample-rate errors are not solved. No blind listening study, cross-architecture release qualification, MPC hardware timing, installation or release is claimed. Original source version identifiers are retained because these are development source/test builds.

Reports, scripts, exact patches, source freezes, full native/reference recordings, callback observations and local binaries remain in `/Users/cnolet/Documents/New project 2/fatstack-parallel-round2-20261217`. Python scripts retain their original absolute local dependency paths; reproduction needs those artifacts or an explicitly documented path remapping. `audit_existing.py`, `audit_wake.py` and `audit_sources.py` reproduce coordinator checks.
