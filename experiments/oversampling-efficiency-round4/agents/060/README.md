# Worker 060: prospective biased high-frequency polarity input

This package freezes only the `biased_hf_polarity` input. It does not render a plugin, measure CPU, or assess fidelity.

The early definition declared quiet/hot scales and a polarity-switch sample but omitted the scale timeline and whether polarity includes DC. Before generating bytes, the coordinator approved the explicit interpretation recorded in `AMENDMENT.json`: positive quiet scale 0.02 before frame 8,191, negative hot scale 3 from frame 8,191, with DC included before scale/polarity. The first 1,024 and last 2,048 frames are positive-zero silence. The original early definition was not changed.

`recipe.py` composes maintained DSP Lab time, tone and stereo functions. Oscillators begin at global zero phase and do not restart at the transition. Float64 tones are added in their declared order, then DC and signed scale; shared stereo assembly casts once to little-endian Float32. `LOCK.json` freezes the recipe, plan, amendment, early definition and installed signal implementation before input generation.

All four complete 16,397-frame stereo inputs pass repeated construction, exact switch-boundary checks and raw-word temporary-file round trips. All four happen to have identical Float32 hashes under the normalized-frequency definition; that is an observed result, not a cross-platform promise. Every word is finite. Moving the switch by one frame changes exactly two words; omitting DC polarity inversion and collapsing stereo also change the expected words. Unsupported rates reject.

DSP Lab disposable audio workspaces were removed after each case. Only scalar records and hashes remain; zero candidate outputs or persistent input audio files were created. Controls and callback schedules are declarations requiring a separately qualified host. Known sample-rate, Color and reference limitations remain open.

Run from the repository root:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/060/verify.py
```
