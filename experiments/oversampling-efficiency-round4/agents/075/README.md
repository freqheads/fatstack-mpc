# Worker 075: cleanup and scalar retention

Bounded audit passed using installed DSP Lab 1.2.0.dev6 at recorded source
`a88aeb1fca6d05d12e6ce8818a9e3cb279d9127a`. No extension was needed:
`dsp_lab.workspace.audio_workspace` owns disposable data and
`dsp_lab.provenance.sha256` hashes surviving evidence.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/075/audit.py
```

The four sampled gzip archives (holdout metrics, commands, output manifest,
and tails511 released1x) match their compressed and decompressed historical
SHA256 values. All 43,560 sampled JSON/JSONL records parsed and matched recorded
counts. The result retains each hash and checks all 13 archive paths exist.

The prior cleanup receipt and inventory hashes agree. All 11,641 referenced
derived output arrays, historically totaling 10,842,057,600 logical bytes, are
currently absent. These are historical output hashes, not newly verified
audio. No missing audio was reconstructed. Source-path availability is recorded
separately for each sampled scalar stream.

The actual round-four study file census and owned temporary stage inventories
are in `result.json`. A deliberate exception after writing 4,096 disposable
bytes verifies failure cleanup: both file and workspace disappear. Decoded
scalar sample workspaces also disappear. The owned stage ends with zero files
and zero retained bytes; this worker created no new audio corpus. The study
census is a concurrent snapshot, not a claim about all workers' temporary
trees or global disk usage.

An initial invocation used the wrong parent depth for the repository path and
failed before processing; the corrected invocation passed. This failure is
retained in the execution history. No clocks, renders, network, Git, device,
production or shared edits occurred. No jobs remain.
