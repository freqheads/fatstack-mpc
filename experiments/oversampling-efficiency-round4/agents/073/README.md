# Worker 073: private package boundary audit

The coordinator's actual planned-history package passes this bounded independent
audit. All 29 headers have identical bytes in frozen source, wheel, sdist and
installed include tree. Every internal `dsp_lab/` include resolves in the wheel.
All four proposal contracts and the runnable example match the sdist; all wheel
RECORD digests and sizes validate. The frozen source manifest has no drift.

A fresh executable built from the sdist example using installed wheel headers
and explicit external CMSIS headers/objects passes its history-copy assertions.
Its dependency list contains installed DSP Lab headers, with no private source
fallback. Compiling without a DSP Lab include directory, or with an empty owned
include directory, fails with the missing header diagnostic as expected. No
environment include variables are inherited by these probes.

The four retained source/wheel library pairs still match their recorded binary
hashes. The existing report contains 160 comparisons with zero unequal Float
words and matching source/wheel output hashes in every record. Its shared-suite
receipt reports 122 tests, six skipped, exit zero. These records were inspected,
not recaptured, and the full suite was not duplicated.

Worker 002 is a separate standalone deferred-queue proposal: its 7.12× queue-push
regression and lack of full-consumer integration remain. Its private header is
not the root package's lived-unsafe-extrema header. Root package qualification
does not close worker 002's integration or CPU gaps.

Reproduce from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/073/audit.py
```

The audit requires the retained coordinator package stage and CMSIS objects.
Fresh probe files live only in `/private/tmp/fatstack-r4-073`. Exact compiler
arguments, outputs, source/archive hashes, checks and limitations are in
`result.json`; the input lock is `PLAN.json`. No clocks, network, Git, device,
production changes, audio corpus, full-wrapper render or hardware tests were
performed. The proposal remains private and unpinned. No jobs remain running.
