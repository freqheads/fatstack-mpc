# Fatstack 1.3 release record

Version 1.3.0 restores the accepted control-owned selection indicators, enables
CMSIS f64 oversampling on ARM64 MPC and updates the product description. ARM32
retains the existing FIR; 1× remains the default. Identity, presets and latency
are preserved. Changes are described separately from the product description.

[Validation](VALIDATION.json) and [checksums](SHA256SUMS) identify the actual
artifacts and checked scope. [Core checks](core-checks.json),
[native exact comparisons](oversampling-comparison.json) and the
[per-target backend record](fir-backends.json) retain commands and measurements.

All seven current core groups, the 18-check native host, both Mac architectures,
160 native exact comparisons, six Python tests, both catalog checks and both
scratch installer tests pass. Installer tests supply the provided firmware and
mount test inputs because macOS lacks MPC firmware files and Linux /proc/mounts.

Published at the user’s request without a new exact-1.3 device check. Earlier UI acceptance used 1.2-version
metadata and a diagnostic label, and is not relabelled as a 1.3 test. Prior MPC
standalone CPU results are not whole-project CPU measurements. Gen1 hardware
and universal equality are unverified. Historical negative-control fixtures were
removed during cleanup; that suite was not rerun. No new commercial-reference
recordings were made. Mac signing is ad-hoc; binary reproducibility is not claimed.
See the [release notes](RELEASE.md) for user-facing changes and installation.

## Device verification after publication

The user tested the exact published 1.3.0 SDK archive on MPC XL (Gen2), OS
3.11.0.12, on 2026-12-22 and reported “It works.” The official SDK updated the
plugin, verified all 71 file sizes and restarted the MPC app successfully.
[Device receipt](DEVICE-VERIFICATION.json) records the archive hash and scope.
This is normal-use smoke acceptance; no new detailed save/reload checklist,
Gen1 test or device uninstall test is inferred. Published ZIPs and the release
tag are unchanged. The original publication-time validation above is retained.
