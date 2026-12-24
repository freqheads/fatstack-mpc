# Worker 057: callback capacity and odd tails

Actual SDK callback tests cover balanced and current sparse050, adaptive and fixed, at 44.1/48 kHz. The callback sequence is 1, 37, 128, 511, 4096, 37, 1, 511, 128, 13 frames, with 463 silent tail frames and two reset passes. Each is repeated with a 4096-frame initial preparation, a small preparation plus host size notifications, and a small preparation without size notifications.

All 480 callbacks preserve immediate input/output canaries, finite output, 17 parameters and the reported 32-frame delay. Intercepted C++ new/new[] calls during callbacks total zero. Host-notified growth produces byte-identical output to preparation for 4096 with the same callback partition.

Strict equality is not universal: seven of eight variant/rate cases differ by one float word under unnotified internal chunking, at most 9.525117460033039e-30. Reset comparisons differ by at most 2.8594e-29. These failures are retained without relaxing a tolerance. The known worker054 cross-partition failure is separate; this test preserves identical host partitions across capacity cases and does not investigate that cause.

The initial direct-prepare probe left SDK preparation pending and produced misleading first-pass lifecycle differences at 44.1 kHz. Its full record remains in first-lifecycle-result.json. The final probe uses actual SDK mains-on preparation before controls/reset. No source fix is proposed from that diagnostic.

Existing balanced and sparse050 SDK test binaries were rerun successfully: each reports 21 assertions, actual chunk dispatch, and 12,288 released legacy automation words with zero unequal words. No production, SDK, parameter mapping or dependency changes were made.

Run with `/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/057/run.py`. Disposable binaries and raw numeric arrays are under `/private/tmp/fatstack-r3-057`. Allocation interception covers C++ new/new[], not direct malloc or aligned allocation. No CPU, hardware, listening, universal reset equality or measured latency claim is made. Existing DSP Lab provenance helpers supply artifact hashes; no new reusable API was introduced.
