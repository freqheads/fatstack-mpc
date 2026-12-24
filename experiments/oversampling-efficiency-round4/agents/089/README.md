# Worker 089: allocation failure and capacity boundaries

The actual private `CmsisFirF32::configure` does **not** preserve the active filter after all allocation failures. Reconfiguring reused same-length coefficient storage and injecting `bad_alloc` into subsequent larger-state allocation changes later output. The probe intentionally uses a safe existing-pointer continuation; it does not process after potentially dangling-pointer failures.

Both contraction-off/no-fast-math and native compiler-default builds pass 202 assertions each with the expected failure witness. Eleven invalid process calls reject without output writes or changed continuation; configured zero/null is accepted. Failed reserve growth preserves tested state. Prepared-bank selection survives builder allocation failure; null builder failure retains earlier successful additions as documented. Tracked rejected/zero processing calls allocate zero.

The probe and C++ headers use ASan/UBSan; linked CMSIS objects are **uninstrumented**. This is neither a vendor sanitizer run nor full-wrapper/ARM/MPC qualification. Polyphase multi-allocation failure atomicity remains untested. No clocks, production/shared changes, device operations or jobs remain.

Run from repo root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/089/run.py
```

The command requires the private `/private/tmp/fatstack-r4-089/dsp-lab` tree and CMSIS paths in `LOCK.json`. Header snapshots are retained in `headers/`; the private tree copied the corrected CMSIS baseline plus worker022's bank. `runs.json` retains exact compiler commands and stderr scalars. Its final stdout is empty, so its byte equality is not a waveform claim. `attempt1-*` preserve the first executable probe, which printed the same report to stdout. The initial missing documentation directory copy failure and subsequent scalar-reporting derivative are retained in `attempts.json`.

`dsp-lab-docs.patch` proposes an explicit allocation/error contract for the observed generic API; no runtime fix or dependency promotion is claimed. Callers requiring unchanged-on-error configuration should fully configure a separate owner outside audio before handover. `result.json` retains hashes, scope and failures.
