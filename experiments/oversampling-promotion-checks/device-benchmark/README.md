# Initial MPC benchmark: candidate runtime failure

This initial failure is preserved. The [ARM64 recovery](../arm64-recovery/README.md)
subsequently fixes the missing ELF finalization and completes the device checks
and CPU matrix. The following describes this original failed attempt only.

**Promotion is blocked.** On the actual MPC XL, the released plugin renders the
first fixture successfully through both hosts with identical complete finite
output. The adaptive candidate exits with SIGSEGV (139) on its first selected-1×
render. The protocol stops before any CPU timing. No hardware CPU ratio can be
claimed, including the accepted approximate 2× budget.

| First fixture | Result |
| --- | --- |
| Device | MPC XL, app 3.11.0.12, Linux aarch64 |
| Input | Quiet bass, 44.1 kHz, 128-frame callbacks; Fatness 30, Color 20, Gain−6 dB |
| Released 1×, historical host | 66,163 complete finite stereo frames |
| Released 1×, prepacked host | Same output, word for word |
| Adaptive selected 1× | Exit 139; 528,384 of expected 529,304 stdout bytes received |
| CPU timing samples | Zero; cold qualification did not complete |
| Temporary device files | Both uploaded attempt directories removed successfully |
| Installed plugin / MPC app | No plugin replacement and no restart |

Partial buffered stdout does not localize the crash. It could occur during
processing, output delivery, instance destruction or unload. No backtrace
establishes a cause. Native success and strict ARM linking do not override this
actual target failure. No further target run was attempted after it.

## Protocol and setup failures retained

The user explicitly approved the temporary benchmark at 192.168.1.20. The
original 28.1 MiB payload contains two aarch64 hosts, released ARM64 baseline,
current support-policy adaptive/fixed controls and eight procedural input files.
No plugin skin/package was installed. Files live only in a newly created owned
subdirectory inside Samsung USB's VST2 Plugins folder during each attempt.

1. The [initial plan](RUN-PLAN.json)/[attempt](run-result.json) stops before
   uploading because this minimal Linux has no timeout command. BusyBox also
   lacks that applet; Python/Perl are absent. Read-only utility receipts remain.
2. An optional 5,016-byte POSIX deadline launcher is implemented in an actual
   isolated DSP Lab tree, not as a Fatstack infrastructure copy. Its six
   behavioral tests include actual expiry, inherited blocked/ignored SIGALRM,
   argument/stdin propagation and failure exits. Wheel/sdist resources are
   checked, installed resource compiled, and the shared suite passes 122 tests
   with six skipped (128 run). Initial missing-setuptools and C++ include-path
   environment failures remain alongside the passing validation retry.
3. The first [launcher attempt](run-result-deadline.json) verifies all 14 files,
   but SSH represents the signaled self-test ambiguously; no plugin is loaded.
   Its temporary files are removed. A subsequent shell-status amendment keeps
   the shell waiting and explicitly returns its child's status.
4. The [final plan](RUN-PLAN-status.json)/[run](run-result-status.json) verifies
   all 14 hashes and proves on-device expiry: a five-second sleep is terminated
   after 1.055 seconds with status 142. The release renders pass, the candidate
   segfaults, and all owned files are removed. No numerical failure was retried
   or excluded to obtain favorable timings.

The [summary](RESULT.json) independently checks release output identity,
nonfinite counts, exit status, failed-output length, absence of timing samples
and cleanup receipts. Individual plans identify exact compiler/source/library,
fixture, SDK/DSP Lab proposal and payload hashes.

## Shared helper proposal

[Patch](deadline-dsp-lab.patch), [proposal plan](deadline-PROPOSAL-PLAN.json),
[initial validation](deadline-proposal-result.json),
[corrected-environment validation](deadline-validation-retry.json) and
[amended payload manifest](prepare-result-with-deadline.json) retain the optional
helper. It is compiled from an installed private wheel's source resource and
changes no production pin, DSP kernel, scheduler priority, CPU affinity/governor
or firmware. It supervises a trusted single process that does not mask/rearm
SIGALRM or spawn descendants. No shared proposal is represented as published.

The planned whole-plugin CPU matrix remains unexecuted. The two timing scopes
would preserve their different packing/cache context without subtracting
host overhead. Standalone measurements would still not establish MPC-app
callback deadlines, loaded-project behavior or listening acceptance.

Local binaries/procedural arrays remain outside Git for diagnosis. No audio or
native binary is included in this research archive.
