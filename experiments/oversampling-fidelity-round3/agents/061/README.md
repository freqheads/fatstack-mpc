# Actual AutoGain and meter-state probe

Run `run.py` with the campaign interpreter. `plan.json` freezes the fresh seeded asymmetric stereo diagnostic and exact event boundaries; `result.json` retains commands, source/library/input/shared-header hashes, scalar comparisons and all failures. Local complete stereo/state captures are under `/private/tmp/fatstack-r3-061`.

The probe observes actual SDK instances of BALANCED and current 050, each adaptive build against its own corresponding fixed build at 48 kHz and callbacks 37/511. AutoGain, Mix, Output and selected ceiling change on exact source-frame boundaries; an AG-forced-off controlled replay separates estimator activity from application of compensation. Complete startup, hot input, silence and tails remain, without fitting or trimming.

BALANCED's `autoLevel` differs from its own fixed counterpart by up to 0.0077977300 despite identical input-energy, Mix, Output and AG-blend timelines. The maximum normalized SDK output-meter difference is 0.02384682. 050 adaptive/fixed is exact on this particular witness. AG-on/off changes neither energy estimator nor `autoLevel`, confirming that disabling compensation does not stop estimation. No same-gain reference assumption is used.

Private source exposure only adds a read-only C ABI snapshot; all 16 complete outputs match their corresponding original published local binaries word-for-word. State is sampled after each actual callback, rather than every sample. SDK meter values are normalized readbacks; internal meter peaks and clip-hold sample counters are recorded separately.

Saved-chunk restoration reproduces every observed estimator/meter state exactly. All eight callback-37 audio replays are word-exact. Callback-511 retains eight exact-audio failures, with maximum absolute difference 1.3891341e-17 during silence/tail frames; they are not erased by a tolerance. The original mains-on negative control also remains local: repeated mains-on intentionally preserves state in this adapter, so it cannot be used as a reset oracle.

This is a bounded functional observation, not independent reference fidelity, speed, listening, MPC or production qualification. No generic kernel/infrastructure was added; existing DSP Lab provenance and disposable workspace APIs are reused.
