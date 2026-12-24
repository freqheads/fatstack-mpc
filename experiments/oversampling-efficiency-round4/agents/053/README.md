# 053 — Output-trim target cache

The actual copied corrected CMSIS wrapper now optionally caches only `db(safe(0))`, keyed by the exact Float plain-value bits. It re-reads the live control at reset and each process chunk; SDK automation and direct state loading therefore invalidate by value without depending on notifications. The smoothed double `outputLevel`, original Float-to-double conversion, mapping, arithmetic grouping and rendered output are unchanged. Factory selection still preserves Output. This is a private proposal, not a production optimization.

`run.py` copies the real corrected source and private DSP Lab tree into fresh `/private/tmp/fatstack-r4-053`, adds the documented generic `ScalarValueCache<Value>` header, and builds three complete wrapper probes under each of two native compiler policies. `dsp-lab.patch` contains its header and API contract; `wrapper.patch` is the actual consumer change. Reproduction requires an unused stage path (change `S` in a copied recipe for another run), existing SDK/vendor objects, and:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/053/run.py
```

The frozen plan precedes all executable outputs. Inputs cover stereo startup, normalized −24/+12 dB automation, normalized 2/3 = 0 dB, a factory preset retaining +12 dB, valid legacy and fresh chunk restore, resets, automation to −6 dB and silence/tails. All samples are included; no fitting, trimming or normalization. The probe uses 48 kHz and 37-frame callbacks, 3,552 stereo frames per run.

Both the explicit contraction-off and SDK-default native build cohorts have **0/7,104 unequal words** between rebuilt control and cache. Intentionally disabling key invalidation causes **5,264/7,104 unequal words** in each cohort. All six compiles and six executions succeeded. The original core contraction pragma remains present under both recipes; these are same-policy preservation checks, not cross-policy or ARM parity claims.

`result.json` retains commands, source/probe/patch/output hashes, byte counts and all scalar comparisons. No arrays/audio corpus was retained. No CPU clocks, timing, device, Git, network, production/shared changes or jobs remain. This bounded cohort does not establish CPU savings, whole-product acceptance, audibility or MPC behavior. Known campaign fidelity/sample-rate failures are unaffected.
