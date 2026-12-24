# Worker 050: mixed-route bookkeeping

The actual private DSP Lab tree adds `RouteLedger<Routes,Channels>` with a documented API, runnable example and reconstructible patch. It owns current/previous/pending route IDs and per-channel frame evidence. Requests wait while a fade is active; an explicit safety event cancels the fade and requests warmup only when its safety route is not already live. A frame cannot finish until every active route has both channels tagged for its epoch and frame. Reset aborts partial evidence.

The independent explicit from/to FSM oracle passes **1,133,260 checks**, **80,044 frame steps**, **80,044 partial-channel rejections**, **160,088 stale-proof rejections**, **1,348 pending requests**, **184 live / 644 cold safety events** and **144 scheduled resets**, per compiler policy. Callback partitions are 1, 37, 128 and 511. Both native contraction-off/no-fast-math and compiler-default builds have identical scalar output. There are 1,116 witnesses where rendering the pending route would omit a required route, and 80,044 where a left-only readiness shortcut would complete prematurely. These are FSM/readiness witnesses, not audio failures or listening claims.

This complements 036's fade clock and 035's state-divergence sentinel: it implements neither. The caller owns the fade clock and arithmetic, actual DSP state, warmup, coefficients and route mapping. `submit` is an attestation, not a mechanical proof of correct samples; frame/epoch reuse, false fade state or fabricated submissions violate preconditions. No actual CMSIS/full-wrapper integration or numerical audio preservation is claimed. The existing 8 kHz Color, 44.1 kHz startup, FIR tail and response failures remain open. No CPU, fidelity, instruction-count, ARM/MPC or listening claim is made. No production, shared tree, Git, network or device operation was performed; no audio corpus was created.

Reproduce from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/050/run.py
```

The compiled header is `/private/tmp/fatstack-r4-050/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_route_ledger.hpp`; the probe compiles from that actual private tree. Agent source snapshots are archival, not include fallbacks. Maintained DSP Lab `compare_programs` handles compilation, execution and disposable build cleanup. Commands and scalar output are in `runs.json`; input/source/flags are frozen in `LOCK.json`.

The first successful run retained stdout hashes but omitted readable scalar output because of the shared API's return shape. A named diagnostic-only derivative adds matching stderr output. Its original source, lock and results remain as `*.initial`; `DERIVATIVE.json` records the reason. No schedule or assertion changed. Private source remains available; temporary probe binaries were released. No jobs remain.
