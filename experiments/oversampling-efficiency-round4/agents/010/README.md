# Worker 010: shared coefficient bytes, independent signal state

The private DSP Lab derivative shares immutable reversed coefficient vectors between otherwise independent CMSIS kernels. This differs from worker 008's copy-compatibility tokens: it removes the per-instance duplicate coefficient vector itself while leaving the original state-copy compatibility checks in place.

Both contraction-off and compiler-default header builds pass 601 checks, including 9,312 word-exact output comparisons each against the original corrected-baseline class. Eighty-four stereo blocks differ between channels, confirming that the probe exercises independent signals. Resetting or reconfiguring one channel preserves its peer. Signed-zero coefficients remain distinct, differing capacities share only coefficient bytes, and live plans survive peer destruction and moves.

The two tested pairs avoid 528 bytes of duplicate coefficient-vector capacity. Registry, mutex, weak/shared ownership, configure scans and transient allocations add costs; no total-memory or CPU improvement is claimed. No full-wrapper, wheel or ARM execution was performed. The known sample-rate/Color and reference qualification limits remain open. No production files changed and no clocks ran.

The initial compile failed because a local variable shadowed the accessor. Its failure report and source lock remain in `attempt1-*`; the corrected source was frozen again before successful probes. `LOCK.json`, `runs.json` and `result.json` preserve exact commands, binary hashes and scalar outcomes. Generic code was compiled from `/private/tmp/fatstack-r4-010/dsp-lab/src/dsp_lab/include`, not the retained snapshot in this report directory.

Run `python3 experiments/oversampling-efficiency-round4/agents/010/run.py` from the repository root. Subsequent executions retain new locks/results in a fresh owned temporary replay directory rather than replacing the original receipts. The private tree and control header must still exist. `dsp-lab.patch` reproduces the header and contract change against the corrected baseline's private DSP Lab tree.
