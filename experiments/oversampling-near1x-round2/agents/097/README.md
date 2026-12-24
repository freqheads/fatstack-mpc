# Prospective integrated-candidate holdout

The four input recipes and control vectors in `PLAN.json` were frozen before
any outputs from these inputs were captured. The candidate was already selected
from the earlier campaign/interim measurements: this is a prospective holdout
for that candidate, not a claim that candidate selection itself was blind.

Run `run.py --freeze` and then `run.py --render` with the campaign interpreter.
`--render` verifies recipe, input archive and library hashes before rendering.
The plan identifies complete-record engineering gates, host event semantics and
all artifact hashes. Regeneration creates a new timestamped freeze; retain the
committed plan for reproducing this recorded evaluation.

Twelve complete native SDK records pass against both the same-ceiling integrated
standard-tanh graph and original fixed-ceiling double graph. These are four
synthetic numerical diagnostics at three ceilings, not twelve independent
program-material or listening examples. Worst original residual is −144.02 dBFS
RMS / −124.49 dBFS peak. No fitting, normalization or sample omission was used.

One separate fresh-input commoncore capture passes long-reference 64×/128×
convergence: −89.72 dBFS RMS / −46.33 dBFS peak. This diagnostic uses static
external controls and smoothed knee metadata, both reference paths have their
own 128-frame delay, and neither is compared as a whole-wrapper ideal oracle.
It does not establish quality over 1× or remove upstream compressor aliasing.

The existing DSP Lab signal/provenance/transport/metric APIs and the maintained
Fatstack adapter suffice. No generic component, API extension or dependency pin
was added. Dense inputs/output/reference records remain local under
`/private/tmp/fatstack-r2-097/`, identified by hashes in the scalar reports.
No CPU timing, hardware, installation or listening result is claimed.
