# Worker 059: prospective multitone burst inputs

The first input in the coordinator's early frozen definition is now implemented as `recipe.workload(rate)`. It uses the maintained DSP Lab `time_axis`, `tone` and `stereo` APIs. All tones start at zero phase at global sample zero; phase continues through quiet spans and bursts. Ordered Float64 sums are multiplied before the final Float32 stereo cast. Hot windows are half-open, and the first 1,024 and final 2,048 frames are explicitly positive-zero silence. `PLAN.json` and source/function hashes were locked before generating inputs.

All four declared rates produce 16,397-frame complete stereo inputs. Repeated construction and raw little-endian Float32 round trips are word-exact; all samples are finite. The four input hashes and scalar levels are retained in `result.json`. The 48 kHz and 96 kHz inputs happen to be byte-identical because the definition expresses frequency as a fraction of Nyquist; the 8 kHz and 44.1 kHz hashes differ in floating-point phase construction. No claim of universal platform-independent sine low bits is made.

A one-sample burst displacement and collapsing stereo to mono both change words, providing input-recipe negative controls. Undeclared rates reject. Each raw input was hashed through DSP Lab provenance in one disposable DSP Lab audio workspace, read back, then removed. No audio arrays or binaries are retained. The surviving Python recipe reconstructs them from the locked definition.

This package renders **zero candidate outputs** and performs no host control readback or CPU timing. Controls and callback sizes remain declared requirements for a separately verified host, not evidence that a plugin received them. No fidelity, listening, MPC, factor-selector or production qualification follows. Existing sample-rate, passband and reference failures remain open.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/059/verify.py
```

The recipe is FATSTACK-specific input composition; no new generic DSP Lab infrastructure was needed or copied locally. Shared signal generation, disposable workspace, file hashes, JSON writing and RMS measurement use installed maintained DSP Lab APIs.
