# Research and measurement archive

For a concise explanation of Fatstack's sound, start with
[sound and validation](../docs/RESEARCH.md). For changes between released versions,
read the [release notes](../RELEASE_NOTES.md).

## Find the evidence

- [Experiment campaigns and research implementations](INDEX.md), with a short outcome for each.
- [Final full-record matching qualification](binary100-refinement-2026-12-18/README.md).
- [1.2 device-verified UI and release validation](releases/1.2.0/README.md).
- [Published 1.1 package and hardware verification](releases/1.1.0/README.md).
- [Published 1.0 package record](releases/1.0.0/README.md) and [historical OpenMPC checks](releases/openmpc/README.md).
- [Original documentation and path/hash mapping](documentation-history/README.md).
- [Earlier local-only lifecycle study: recovery limits](session-history/2026-12-17-lifecycle.md).

The index brings `measurements/` and `experiments/` together without moving
source candidates or rewriting their numerical evidence. Historical reports
describe their own versions: “not installed” or “unresolved” is a statement
about that checkpoint. The [1.1 release record](releases/1.1.0/README.md)
establishes the later release status.

## Read results without double-counting

Whole-record raw reference matching, stage-conditional predictions, internal
wrapper parity, engineering timing and perceptual proxies answer different
questions. Reused recordings, overlapping panels, grid points, worker tasks and
validation reruns are not independent new experiments. Keep rejected sources,
failed guards, missing fixtures and nonfinite-reference failures visible.

This repository retains reports, metrics, hashes and selected source/patches.
It is not a complete capture store. Audio is intentionally untracked and some
old local outputs were deleted during requested cleanup. A hash is provenance,
not proof that a file remains available. Do not infer fresh listening results
or successful rerenders from an old report. Literal acquisition paths in
machine evidence remain historical; Markdown links were repaired after docs moved.

For a new campaign, follow the [comparison workflow](../docs/COMPARISON.md),
add a report and an entry in `studies.json`, then run
`python scripts/index_research.py`. `catalog.json` and `catalog.csv` are generated
navigation aids. They inventory retained files and report hashes, not a new
numerical or listening validation.
