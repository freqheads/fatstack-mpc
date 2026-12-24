# Repository and evidence checks

The coordinator's [independent acceptance](../agents/100/ACCEPTANCE.md) covers the 100 actual agents, final locks, 1,200 captures, 600 final CPU comparisons and 2,400 pairs. It records the failed or unqualified paths rather than promoting either finalist.

The private DSP Lab package runs 122 shared tests: 116 pass and six skip. Eight wrapper libraries rebuilt using installed wheel headers only; all 320 source/wheel comparisons are exact. The root repository's six lifecycle/streaming unit tests pass. The [reconstruction check](reconstruction/check.json) applies the retained patches to isolated public-header/main-source copies and verifies all 57 target byte hashes.

The research registry excludes volatile Python caches and Finder metadata so generated counts remain portable between checkouts. Finalization regenerates `measurements/INDEX.md`, `catalog.json` and `catalog.csv`, verifies them with `scripts/index_research.py --check`, and checks tracked audio/dense-array hygiene after staging. No compiled native binary is present in this study archive. Source, scalar measurements and provenance are retained.

Main's earlier pushed commit has passing audio hygiene and Ubuntu runtime parity. Its [macOS parity job](https://github.com/freqheads/fatstack-mpc/actions/runs/51619219932) never started: GitHub could not acquire a hosted arm64 runner, including the failed-job retry. This is not recorded as a passing macOS CI test or a demonstrated source failure. No workflow/runner policy was changed to hide it.

This research changes no production DSP, UI, dependency pin, default, installed plugin or device state. The new numerical policies remain private experiments, with native Mac evidence and the limits in the main study report. No additional build or CPU job remains active.

Whitespace review excludes literal patch payloads and the two frozen measured-source files `agents/065/baseline.cpp` and `coordinator/qualify_process_host.py`, which retain their original trailing whitespace and recorded hashes. The maintained documentation/index changes and other staged source pass the check.
