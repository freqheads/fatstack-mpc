# Worker 083: independent package audit

The BALANCED, sparse050 and coherent contiguous distributions pass this bounded artifact and installed-header audit. All six archive hashes match their primary reports. Wheel RECORD entries verify, and all 84 header entries across the three packages match the corresponding sdist and installed bytes. All 12 parent-built library artifact hashes match the published local reports; no primary plugin build or audio comparison was repeated.

Installed-only probes compile all shipped headers together except the explicit opt-in Vital header, with external CMSIS includes supplied. Three positive/missing-header pairs reject the intended missing header; sparse controls remove a transitive dependency in a private copied installation. No source-tree DSP include root is passed.

The coherent installed headers independently compile and run the existing sparse contract (65,563 exact outputs plus lifecycle checks) and monotonic-window contract (300,000 exact checks over 100,000 frames). This is an independent execution with reused test designs. Initial sparse linking omitted the four external CMSIS objects and failed; `initial-attempt.json` preserves that failure. The corrected commands explicitly link and hash those existing objects.

The sdists include 40/43/45 documentation files respectively. None of the wheels installs standalone prose contract documents. Header/API closure and executable contracts pass, but a claim that prose contracts are installed by the wheel would be unsupported.

Run from any directory:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python /Users/cnolet/Documents/New\ project\ 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-fidelity-round3/agents/083/run.py
```

`result.json` retains archive inventories, command diagnostics, hashes and scalar metrics. Disposable copied headers, sources and binaries are under `/private/tmp/fatstack-r3-083`. No package rebuild, full-suite rerun, CPU timing, hardware, listening or promotion claim is made. Parent 192-record comparisons are not independent evidence from this worker.
