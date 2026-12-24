# Developing Fatstack

Build from the [build guide](BUILD.md), then use the checks below for the area
you change. The [user guide](USER_GUIDE.md) describes the controls; the
[research summary](RESEARCH.md) explains the measured sound and its limits.

## Where changes belong

| Location | Purpose |
| --- | --- |
| `plugins/Fatstack/src/` | Canonical DSP, arithmetic helpers and four-control reference plugin |
| `desktop/` | JUCE VST3 wrapper, state conversion, validator and offline renderer |
| `mpc-skin/plugins/Fatstack/` | Released MPC wrapper, 17 parameters, UI and assets |
| `mpc-skin/sync_core.py` | Synchronizes the canonical DSP into `FatstackCore.h` and helper headers |
| `plugins/Fatstack/tests/` | Color, controller, limiter, forcing and overflow regressions |
| `mpc-skin/tests/` | Core parity, features, lifecycle, state, meters and skin checks |
| `measurements/` | Dated evidence and release-validation records |
| `experiments/` | Independent research implementations; inclusion does not imply adoption |

Edit canonical processing code first, run `python3 mpc-skin/sync_core.py`, and
review the generated core changes together. Preserve the explicit Float/FMA
rounding boundaries: algebraically equivalent expressions can change output.
Do not substitute a rejected research source for the released core.

## Compatibility contracts

Preserve plugin identity, parameter IDs/order, state versions and seven presets.
The raw core owns four controls; the MPC wrapper exposes 17 parameters. The
historical Wide prototype has a separate identity and its own state schema.

Gain spans −36 to +36 dB. Legacy plain-value states preserve physical levels
within Float precision. Old external normalized automation outside the center
cannot be inferred automatically. Factory preset changes preserve Output trim.
New instances and factory presets use 1× oversampling; saved choices are restored.
Normal MPC builds use adaptive limiter-only processing for the selected 2×/4×/8×
ceiling. Retain the measured guard/filter/tanh configuration; do not substitute
the older 2×/8× research prototype. Existing chunks without adaptive graph state
keep the previous graph. See BUILD.md for explicit comparison profiles.

Treat reset, reactivation, block-size notification and sample-rate setup as
distinct lifecycle events. Keep allocation and scratch growth outside audio
processing. Preserve the raw core's zero reported latency and the MPC wrapper's
32-frame delay; compare wrapper/core parity at that declared delay.

## Run the relevant checks

Install the [pinned Python tooling](DSP_LAB.md), then run the ordinary checks:

```sh
python -m unittest discover -s tests -v
python scripts/check_no_audio.py
```

For DSP changes, use the owned regressions; they do not require Sausage Fattener:

```sh
python plugins/Fatstack/tests/run_color_regressions.py --sdk-framework /path/to/sdk/framework --sanitizers --negative-controls
python plugins/Fatstack/tests/run_dsp_regressions.py --sdk-framework /path/to/sdk/framework --sanitizers --negative-controls
python mpc-skin/tests/run_core_checks.py --sdk /path/to/sdk --output /path/to/fresh-checks --tests core_sync core_parity features autogain skin meter_clipping lifecycle
```

`run_control_contracts.py --help` describes the additional source, forcing-helper
and output inputs for the control-contract runner.

Run the [desktop validator and Gain-state test](../desktop/README.md) for wrapper,
state or parameter changes. Negative controls deliberately break behavior and
must fail the intended checks. Passing these checks establishes their recorded
contracts; it does not replace a new reference comparison or hardware test.

## Experiments and evidence

Use the [comparison workflow](COMPARISON.md), declare a hypothesis and acceptance
rule before examining the new result, and read the [existing study index](../measurements/INDEX.md)
to avoid repeating failed mechanisms. Keep reused regression material separate
from fresh prospective captures. Retain failed cases and record the source,
input/reference hashes, rate, block size, controls, state history and latency.

Generate test audio in memory or in [owned temporary storage](TEST-AUDIO.md).
Commit small reports, definitions, patches and hashes rather than waveforms,
dense sample arrays or vendor binaries. Shared infrastructure belongs in
[DSP Lab](DSP_LAB.md); Fatstack recipes, policies and tests stay here. Add a
human-readable report to a dated study and update the catalog with
`python scripts/index_research.py` after adding a campaign to `measurements/studies.json`.

## Reusable runtime DSP

See [runtime integration](RUNTIME_DSP.md) for shared blocks, per-plugin settings, build dependencies and the exact-output regression command. Prefer parameterized shared mechanisms before adding local copies. Sound-specific design and acceptance remain in this plugin.
