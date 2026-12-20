# OpenMPC initial prerelease 0.2.13

The user approved registration and MIT licensing. This release reconciles MIT branch ed7335a with completed raw/core e7dd745/750dd1c (canonical raw 0.2.6) and the latest user-supplied FreqHeads skin. Existing plugin identity, 15 parameter IDs/order, defaults, latency, idle recovery and Output-preserving presets are retained. This is an offline-validated preview, not a claim of hardware verification or exact identity with a commercial plugin.

The user requested +6 dB meter headroom and upper clipping cells that reflect held overload height. Output remains −24…+12 dB; its extra heading/number captions are removed and unlabeled guide marks match adjacent meter rows. The generated screenshot shows native live-control assets at the reference's example settings; supported live font metrics can differ slightly on hardware. Knob/ring lighting, LED density and fader finish are native approximations.

Packaging tools are pinned to open-mpc/mpc-vst-plugins cdcc2008527e307fb631ccd0b0bfd1a38f68f7c9. Native and both ARM builds pass SDK validation. Portable canonical per-CPU catalog checks pass with five disclosed filmstrip-height warnings (127 frames retained). RELEASE-CHECKS.json and SHA256SUMS record final artifacts, exact packaged UI/binary/notices and test hashes. The source tree and tag contain the MIT LICENSE; packaged BSD math and SDK/installer MIT notices are retained. No proprietary firmware, Steinberg SDK or bundled audio samples are included.

Use sdk_release.py with --version 0.2.13 --id fatstack --repo cjnolet/fatstack-mpc --license MIT --requires "MPC OS 3.10.1 or later", then sdk_zip.py and catalog_check.py --catalog --expect-id fatstack --expect-repo cjnolet/fatstack-mpc --require-portable for both architectures.

This replaces the private 0.2.11 registration preparation and earlier 0.2.13 drafts; none were published. Installed 0.2.11 remains the device baseline. All device actions are paused for the user's OS update; public catalog preparation does not install or restart anything. New skin/touch/menu behavior, long-idle recovery and MPC CPU remain unconfirmed. No tested.json claim is added for this preview.
