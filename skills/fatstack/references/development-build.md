# Development and builds

Read `docs/BUILD.md`, `docs/DEVELOPMENT.md` and `docs/DSP_LAB.md` in the
intended checkout. Use its current dependency pins, not a hardcoded old SDK.

## Python tooling

From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Use this interpreter for experiments/tests. For any reusable infrastructure,
consult DSP Lab's `docs/USAGE.md` and `docs/DEVELOPING.md`; extend shared mechanisms
there when necessary. Plugin-specific semantics stay in Fatstack. Preserve
compatibility and pin the approved available shared commit after validation.

## Build

For the released MPC project, supply a supported MPC Plugin SDK checkout:

```sh
python scripts/build_mpc.py --sdk /absolute/path/to/mpc-plugin-builder-sdk
```

The runner uses a fresh isolated `build-mpc/Fatstack` stage by default and runs
validation/native host checks. Choose an unused `--stage` for another build.
Do not replace `mpc-skin/plugins/Fatstack` with the four-control reference project.

For macOS VST3, use the exact dependencies and commands in `desktop/README.md`.
The documented build uses JUCE 8.0.12, the pinned SDK, CMake 3.22+, Ninja and Apple
command-line tools; confirm those pins before relying on them. Configure
`desktop/` with `JUCE_DIR` and `MPC_SDK_DIR`, build `FATSTACK_VST3`, sign after
JUCE metadata generation, and run `FatstackValidate`. Use the universal
architecture flags for a release requiring arm64/x86_64. Neither build installs.

## Change and verify

Edit canonical DSP/helpers under `plugins/Fatstack/src/`, synchronize with
`python mpc-skin/sync_core.py`, and review generated core changes together.
Keep explicit rounding/FMA order and controller/lifecycle distinctions.

Run the checks relevant to the change:

```sh
python -m unittest discover -s tests -v
python scripts/check_no_audio.py
python plugins/Fatstack/tests/run_color_regressions.py --sdk-framework /absolute/sdk/framework --sanitizers --negative-controls
python plugins/Fatstack/tests/run_dsp_regressions.py --sdk-framework /absolute/sdk/framework --sanitizers --negative-controls
python mpc-skin/tests/run_core_checks.py --sdk /absolute/sdk --output /absolute/fresh-results --tests core_sync core_parity features autogain skin meter_clipping lifecycle
```

`run_control_contracts.py --help` describes its additional required source,
forcing-helper and output inputs. Use the desktop Gain-state test for mapping
or state changes; use `mpc-skin/tests/run_plugin_hosts.py --help` for the
available wrapper/state host checks. Inspect actual entry points before claiming
a flag or test exists. Negative controls must fail their intended checks.

Use DSP Lab's in-memory signals and temporary-audio workspace through the
existing adapters. Retain scalar reports outside scratch storage. Re-run
reference audio only when needed; never synthesize a missing reference result.
Record relevant checks, limitations and any untested architecture/hardware.
