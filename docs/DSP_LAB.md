# FATSTACK experiment tools and DSP Lab

[FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) provides the shared
experiment infrastructure for the FreqHeads plugins. Its
[user guide](https://github.com/freqheads/dsp-lab/blob/main/docs/USAGE.md),
[build/install guide](https://github.com/freqheads/dsp-lab/blob/main/docs/BUILD_INSTALL.md),
and [developer guide](https://github.com/freqheads/dsp-lab/blob/main/docs/DEVELOPING.md)
explain the common tools and how to contribute.

## Install the experiment tools

Run these commands from this repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Use `.venv\Scripts\Activate.ps1` to activate on Windows. Use this same Python
for tests and experiments. The requirements file pins a full DSP Lab commit;
updating shared `main` does not change a capture's selected implementation.
DSP Lab itself requires no C++ build. Native renderers still use this plugin's
own compiler/SDK instructions. Released MPC/DAW plugin installation does not
require DSP Lab.

## Existing commands

For WAV analysis and temporary-audio checks:

```sh
python tools/compare.py generate measurements/input --probe noise
python tools/compare.py compare /absolute/reference /absolute/candidate measurements/comparison.json
python -m unittest discover -s tests -v
python tools/check_no_audio.py
```

The comparison command pairs same-named WAVs in two directories. It preserves
FATSTACK's original 44.1 kHz normalization, cross-correlation alignment, residual,
and harmonic calculations. Probe generation is explicit; normal validation
uses one procedural input at a time without retaining audio.

To host a local effect, install `python -m pip install -r tools/requirements.txt`,
then follow `python tools/render_reference.py --help` and the existing capture
settings. Host loading, capture provenance, scratch storage, signal/metric primitives,
and SDK WAV validation use DSP Lab. Named probes, analysis settings, report
policies, and all plugin-specific tests stay in this repository. Existing parameter mappings, gain unit confirmation,
reference binaries, fitting models, volatile-meter identities, and historical
research remain here. See [build instructions](BUILD.md) for the MPC SDK host.

## Reproducibility and contributing

Keep generated audio local and record capture settings, input/reference/native
binary hashes, source commits, rate/block, reset, and latency behavior. Existing
archived experiments remain associated with their original source revisions.
Do not replace old evidence when upgrading the tooling.

Reusable host, I/O, signal/metric primitives, scheduling, provenance, or inspection improvements
belong in DSP Lab. Plugin DSP, parameter semantics, and acceptance criteria
belong here. Validate a shared change, publish its commit, then update
`requirements-dsp-lab.txt` and run the affected tests. The DSP Lab developer
guide describes this process.
