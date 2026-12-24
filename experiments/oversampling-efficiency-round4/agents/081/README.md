# 081: retained old-holdout regression census

Independent parsing confirms **11,640 rendered manifest records**, 11,640 commands and **17,280 comparison rows**. All three compressed archives match their archived compressed and decompressed SHA-256 receipts. Every manifest ID is unique and has a command; all complete stereo comparison rows retain zero offset, original frame count and no normalization.

The matched-fixed screen remains **3,780/3,840**, with all **60 failures** confined to `8000-color_controls`: `balanced`, `balanced_contiguous`, `permit045`, `post_balanced` and `post_contiguous`, each at 2×/4×/8× and callbacks 1/37/128/511. Worst RMS residual is −40.45367670818568 dBFS and peak −24.33937436713218 dBFS. Every failed scalar row is retained in `failures.json`.

Default 1× and adaptive 1× each retain **960/960 word-exact** comparisons to released 1×. An independent join of archived output SHA-256 identities confirms both 960-record counts. These are historical identities, not a new sample capture.

All **11,641** inventoried arrays (including the additional smoke output), totaling **10,842,057,600 bytes**, are currently absent. No array was reconstructed. Every manifest hash and byte count agrees with the deletion inventory. The immutable historical source locks currently match all **1,150/1,150** source/dependency paths and **852/852** host paths. This verifies retained identities, not historical compiler-to-binary reproducibility; previously recorded closure limits remain.

Current worker063 evidence retains 24 startup partition failures, with all 128 instrumented outputs exact to same-policy controls. Worker064 retains the 8 kHz complete-record failure under both wrapper policies and localizes its large discrepancy to tail native handover. These workers reuse old fixtures as regressions; they are not fresh prospective holdouts or fidelity-over-1× evidence.

Two negative checks reject fabricated rendered counts of 11,639 and 11,641. Pre-audit hashes in `LOCK.json` still match after audit. `result.json` records archive hashes, the full comparison census, current regression summaries, source availability, exact command and limits. No old evidence was modified, and no builds, rendering, CPU clocks, network, Git, hardware or production operations occurred. No jobs remain.

Reproduce:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/081/audit.py
```

The first invocation had a Python duplicate-keyword syntax error before execution; the corrected command completed successfully. The owned `/private/tmp/fatstack-r4-081` stage contains no audio or build products.
