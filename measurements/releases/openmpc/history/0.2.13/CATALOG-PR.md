## What and why

Add FATSTACK, an MIT-licensed stereo saturation and peak-compression effect by Corey Nolet, from cjnolet/fatstack-mpc. This is a one-file catalog entry from a topic branch. Requires MPC OS 3.10.1 or later; MPC Sample Knob FX needs firmware 1.4.0+.

Release: https://github.com/cjnolet/fatstack-mpc/releases/tag/fatstack-mpc-v0.2.13 (prerelease, offline only for this version). Source/tag: `0469c9dccfd9d091b3ef253facfac3f8b35b9f6a`. The root LICENSE and packaged LICENSE.txt are MIT; the BSD fastapprox and MIT SDK/OpenMPC-tool notices are retained. No bundled audio samples, proprietary firmware or Steinberg SDK are included.

The screenshot is pinned to that commit and is an offline composition of the shipped native control assets, **not a device capture**. FATSTACK/FreqHeads is the supplied plugin branding; the skin does not use the modeled commercial product's wordmark/logo. Native knob/ring lighting, LED density and fader finish approximate the reference artwork. New skin/touch/menu behavior, extended meter-idle recovery and MPC CPU remain unconfirmed on hardware. No `tested.json` or Verified claim is added for this preview; prerelease classification should remain Experimental.

Both per-CPU archives pass the current-main portable catalog checker. Output for armv7 (aarch64 has the same five warnings):

```text
warning: Plugin Skins/main-bi.png is 30988 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/main-uni.png is 30988 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/meter-clip.png is 28702 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/meter-live.png is 28702 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/output-live.png is 29210 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
OK: fatstack 0.2.13 (5 warnings)
```

The 127-frame filmstrips are retained; those height warnings are disclosed. The Akai SDK native/ARM32/ARM64 builds and validator pass with zero errors/warnings. Actual public release import:

```text
python3 tools/catalog_build.py --require-portable fatstack
1 entries checked for the portable layout (0 more built for their dependencies), 0 problems

python3 tools/catalog_build.py --check-registry
559 entries, 18 closed-source, 13 collections, 105 listings, 0 problems
```

SHA-256 (verified against GitHub's uploaded-asset digests):

```text
FATSTACK-0.2.13-mpc-aarch64.zip  46552a93fe4ce789f6a438445363ff18c45bdaa4f201da6d4248723713cba2b3
FATSTACK-0.2.13-mpc-armv7.zip  59500605432cad482b26ef02f96adb5fe1dddae1ecc14cd2b75d5f06971dbfde
FATSTACK-0.2.13-mpc-sdk.zip  093912a258d4d23d38c2fdfbe363c899f91f13998c178d14ebe76f99079f196c
```

Source validation is committed under `mpc-skin/integration-v0213/freqheads-final`: ASan/UBSan, native/ARM32/ARM64, canonical FATSTACK parity (2,293,095 samples/max0 after 32 frames), 84 Output trim cases, 42 clip cases, 54 Auto Gain cases, 84 Output-preserving preset/reselection cases, and native/instrumented idle hosts with 54 recoveries and 11,624,580 exact same-core audio samples each. These are internal FATSTACK checks, not a claim of sample identity with another commercial plugin.

The upstream `tools/test_catalog.py` suite was also attempted unchanged on macOS: 328 tests, 24 failures, 38 errors, 1 skip. These are host-environment fixture failures: installer tests assume Linux `/proc/mounts`, and sandboxed local HTTP/git fixtures were denied. The relevant registry, package and real public-import checks above pass. This PR changes no upstream tools or tests; Linux CI remains the full-suite check.

## Checks

- [x] Offline first: native host simulator, ASan/UBSan and UI previews completed; registry, per-CPU portable package checks and actual public catalog import pass (upstream macOS fixture limits noted above).
- [x] Marked **offline only** for 0.2.13 here, in release notes and source records; no hardware/CPU claim.
- [x] Catalog-conformant: both CPU archives pass `catalog_check.py --catalog --require-portable`; five height warnings disclosed.
- [x] No other manufacturer's names/logos in skin artwork, screenshot or plugin name; plugin's supplied FATSTACK/FreqHeads branding only.
- [x] Initial prerelease: no Verified claim or new `tested.json` record.
- [x] Style/tags use current vocabulary: distortion; saturation, compressor, metering.
- [x] One catalog entry, topic branch, per-archive hashes/output above, screenshot pinned to source commit.
- [x] Source/release/build/license/validation docs synced in the plugin repo; no upstream docs needed for this one-file entry.
- [x] Catalog change is device-generic; no IPs, serials, stock skin files or Steinberg SDK.
