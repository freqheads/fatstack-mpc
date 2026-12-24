# Worker 050: block G and circular history

This private candidate leaves the already-blocked CMSIS interpolation path intact. Every nonlinear Path render prepares the G convolution once for the entire original batch, then consumes those results in original sequential admission, drain, event and fallback order. The old scalar G dot is removed from execution. Both input eligibility history and clipped direct-output history use circular writes. Direct fallback retains newest-first coefficient arithmetic.

Run `run.py` with the configured study venv. It copies worker 044 before edits, builds default/fixed/adaptive and the actual SDK test, then renders all five original workload families at all four factors. Exact differences remain failures in result.json even when engineering screens pass.

This replaces shifting and scalar G work; it does not prove a CPU improvement. Eligibility still scans the full finite history and circular indexing includes modulo. Prepared G also runs on batches where output is discarded by fallback. No timing, device or promotion claim is made.
