# Four-control reference skin

These helpers reproduce the older four-control reference project's skin. The released MPC interface is the separate project under `mpc-skin/plugins/Fatstack`.

From the repository root, run `python mpc-skin/scripts/make_reference_background.py /path/to/approved-mockup.png` to write the reference project's SDK-required background asset. `python mpc-skin/scripts/make_reference_skin.py /path/to/mockup.png /path/to/mpc-plugin-builder-sdk` writes its skin files. Both need Pillow; the custom generator uses the external SDK's unchanged `tools/` interface.

The reference project's `ui.json`, `ui.premium.json` and asset copies remain under `plugins/Fatstack` because they are SDK project inputs. Skin-development code belongs under `mpc-skin/`.
