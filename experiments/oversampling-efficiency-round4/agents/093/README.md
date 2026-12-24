# Worker 093: prior-failure nonrepetition audit

The retained records reject a general sparse-backend speedup claim. Eight selected-8x workload/block records cost more than the corrected CMSIS path when each is compared to released 1x. This is historical native host-processing evidence, not new timing or MPC CPU.

Run from repository root: `python3 experiments/oversampling-efficiency-round4/agents/093/audit.py`. The script verifies the pre-check PLAN hash and parses saved scalar records. No old algorithm is rerun.

| Workload | Callback | Sparse / released 1x | CMSIS / released 1x |
| --- | ---: | ---: | ---: |
| busy_transients | 128 | 2.313685 | 1.747840 |
| busy_transients | 511 | 2.377128 | 1.810647 |
| quiet_to_hot | 128 | 2.415414 | 1.768339 |
| quiet_to_hot | 511 | 2.484255 | 1.800729 |
| silence_wake | 128 | 1.737130 | 1.424988 |
| silence_wake | 511 | 1.758351 | 1.441770 |
| mono_hot | 128 | 1.835310 | 1.488272 |
| mono_hot | 511 | 1.851988 | 1.506928 |

These are reciprocal medians of four paired CPU speedups against release1x. Comparing these columns is descriptive; it is not a direct sparse-versus-CMSIS paired trial. Timing includes the historical Run.process host boundary, with no subtraction. Native contraction-off/no-fast-math is distinct from SDK-default/target execution.

| Current proposal | Concrete mechanism delta | Gate still missing |
| --- | --- | --- |
| 009: Stereo source traversal/phase scheduling with unchanged CMSIS arithmetic | Sparse per-frame G65/event/history shifts (old049); independent from changed stereo traversal. | Half source visits is not half total CPU; needs complete-consumer paired timing. |
| 046: Multistage halfband FIR cascade, changed execution topology | Old009 asymmetric Remez filter failed response gates; current cascade has different stage allocation and kernels. | Five/six current response records fail; default contraction 779/3840 mismatches; no transparent promotion. |
| 048: Direct phase-scattered final-buffer stores | Old036/042/043 residual decomposition regrouped arithmetic; current048 retains accumulation and removes scratch traffic. | Scalar lane stores replace vector destination stores; store/read counts alone cannot establish speedup. |
| 049: Block-major/channel-minor CMSIS schedule with separate channel state | Old037/038 symmetric pre-add accumulation changes rounding; current049 preserves per-channel arithmetic and call sizes. | Still 12288 CMSIS calls in each schedule; fused-channel negative has two wrong right-channel words. |

Exact old witness-record SHA256 values, original source/binary/input hashes and scoped failures are in result.json. This includes residual036 (18/18 exact failures, max 2.6226e-6), symmetry037 (4.76837158203125e-7 ordered difference), symmetry038 (4.172325134277344e-7), repaired residual043 (80/120 exact failures, max 4.112720489501953e-6), and ADAA072 (corrected mode linear20k reference improvement -28.139735109689312 dB). Hashes copied from those records are historical identities, not fresh verification of temporary binaries or deleted arrays.

Four deliberately unsupported speedup claims are rejected, covering halved traversal visits, scratch traffic removal, universal sparse superiority and promotion of unchanged symmetry/residual/ADAA retries. These negative controls test the explicit evidence requirement; they do not measure CPU. Source counts may motivate a changed mechanism but cannot establish a win.

The four current mechanisms are distinct at the source level. None resolves all prior numerical/fidelity failures or establishes complete-consumer CPU improvement. No target hardware, listening or latency acceptance follows. No clocks, builds, audio, network, Git, shared-source or device operations were run. No jobs remain.
