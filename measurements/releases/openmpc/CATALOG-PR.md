## What and why

Add **Fatstack** by **FreqHeads**, an MIT-licensed stereo saturation and peak-compression effect. The public plugin name uses Fatstack casing; the author/manufacturer is the user-approved FreqHeads brand. The stable catalog id remains `fatstack` and plugin UID remains `CnFs`.

Make your leads bigger, your bass hit harder, and your drums demand attention. Fatstack adds body, punch, and attitude to put your sound front and center.

Shape the tone with Fatness and Color, blend the effect with Mix, and manage levels with Auto Gain, a dedicated output fader, and stereo peak meters. Oversampling helps keep higher frequencies clean as you push the effect harder.

Release: https://github.com/cjnolet/fatstack-mpc/releases/tag/fatstack-mpc-v0.2.19 (prerelease). Source and offline screenshot are pinned to that tag. Requires MPC OS 3.10.1+, Enable Enhancements and External Plugin Support. MPC Sample Knob FX needs firmware 1.4.0+ and microSD installation.

The new Oversampling and MIX popups have real captioned choices/slider and dismiss without host idle callbacks; repeated current-value selections also close. The 0.2.18 skin and popup repair were confirmed by the user on MPC XL / OS 3.11.0.12 on December 15, 2026. Version 0.2.19 changes display-name/tab-caption and descriptive metadata only. **This exact version is locally validated and not installed**; no new `tested.json` or Verified claim is added. Gen1 hardware and on-device CPU remain unmeasured. The screenshot is an offline composition of the shipped native assets, not a device capture.

Both per-CPU archives pass the portable checker from upstream main `24c57ae5eac5abbbe706adedfb024c8e63b7052d`. They use current canonical installer templates, with guarded retirement of prior folder names and case-insensitive-volume protection. No upstream tools are modified. The original SDK package and combined SDK alternative retain the exact tested ARM binaries, UI and MIT/BSD notices. No ROMs, audio samples or proprietary firmware is bundled.

Checker output (aarch64 has the same five warnings):

```text
warning: Plugin Skins/main-bi.png is 30988 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/main-uni.png is 30988 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/meter-clip.png is 28702 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/meter-live.png is 28702 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
warning: Plugin Skins/output-live.png is 29210 px tall; keep skin images under 16384 px (fewer or smaller filmstrip frames)
OK: fatstack 0.2.19 (5 warnings)
```

The five established 127-frame filmstrips exceed 16384 pixels. Their height warnings are disclosed; the approved artwork is retained. Registry check: 559 entries, 19 closed-source, 13 collections, 105 listings, 0 problems.

SHA-256 of all uploaded assets:

```text
1071f77ff7c1fb4821abeb450f39127809640c75d10960c662d8fab3e126eb3b  Fatstack-0.2.19-mpc-aarch64.zip
936758bf5e0db33147c275de2081840ccc55e3bec03917538dc02b4cbe97d121  Fatstack-0.2.19-mpc-armv7.zip
9345d6f8e4b00e9ecb7e23537c88a6f40a4ca229a90a043c7c90308a95726a24  Fatstack-0.2.19-mpc-sdk.zip
786a8e26f495267e56424afd307ff8521d97bd6d8e7655a8ddc75829903b89ec  Fatstack-0.2.19-mpc.zip
ebcaa847d977378f10b57f7c78f06f8b47df03c60be325f95fed1f248df90413  RELEASE-CHECKS.json
be0a9b08dca6bb0fbac4c9492e35e4633ca23dbe0557179970105125ed8fe273  mix-popup-preview.png
4f14a3a9619c23ea9f70db014d25173e650506268e5e44a57f8407a411bc68cf  oversampling-popup-preview.png
077129e1252f2324e1cb0718f3d0b9ce78a8e827433da4b865e5948c64f3e1e4  skin-preview.png
```

Source evidence: `docs/openmpc/validation-0.2.19`. Native/ARM32/ARM64 builds and SDK host simulation, ASan/UBSan, no-idle cached-screen popup tests, legacy chunks/presets, 42 clip cases, 54 Auto Gain cases, 2,293,095 exact internal parity samples and native/instrumented recovery hosts (54 recoveries and 11,624,580 exact samples each) pass. Popup hosts compare 379,696 samples each against the approved earlier binary. Metadata tests verify Fatstack/FreqHeads with 17 stable parameters. All 29 PNGs are byte-identical to 0.2.18.

Three unchanged upstream installer tests were attempted on macOS; they stop at the canonical Linux `/proc/mounts` check, absent on macOS. The trace and limitation are recorded. Archive and registry checks pass; Linux CI remains the full upstream test environment.

Linux catalog CI for the updated head **passed**, including the full Tests step, SDK-format ZIP, Knob FX, skin, registry and portable-layout checks: https://github.com/open-mpc/mpc-vst-plugins/actions/runs/49656534377. The actual public-release catalog import also reports one portable entry and zero problems.

## Checks

- [x] Offline plugin, sanitizer, compatibility, popup and package checks pass; environment-specific installer-test limit documented.
- [x] Exact 0.2.19 is marked locally validated, without a new hardware-verification claim; earlier 0.2.18 feedback is version-specific.
- [x] Both CPU archives pass `catalog_check.py --catalog --require-portable`; five filmstrip-height warnings disclosed.
- [x] Plugin/skin/screenshot use the supplied Fatstack/FreqHeads branding; descriptive copy covers the effect itself.
- [x] MIT source and all third-party notices are included; no bundled third-party audio/ROM/firmware.
- [x] Stable id, appropriate distortion style and saturation/compressor/metering tags; pinned screenshot; hashes above.
- [x] One catalog entry on a topic branch. No upstream docs/tools changes are needed for this entry.
- [x] Submission files are device-generic and contain no private device address or serial.
