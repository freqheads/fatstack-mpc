# Native CPU results

Median of per-block pair medians across blocks128/511. All four pairs retained; no pair rejection or overhead subtraction.

1x/2x/4x/8x use earlier F64 limiter-island implementation. released1x is actual released plugin. These fixed paths are NOT kernel-matched new fixed backends or released full-core oversampling factors; savings combine backend and controller changes.

48 kHz; whole callback cost including controller, histories, replay, fades and dispatch; setup excluded. Each row below is against released1×. These are CPU ratios, not MPC utilization percentages.

| Candidate / ceiling | Quiet bass | Busy transients | Quiet to hot | Silence/wake | Mono hot |
| --- | ---: | ---: | ---: | ---: | ---: |
| output_copy / 1x | 1.015× | 1.030× | 1.030× | 1.025× | 1.022× |
| output_copy / 2x | 1.157× | 1.245× | 1.263× | 1.226× | 1.157× |
| output_copy / 4x | 1.134× | 1.416× | 1.424× | 1.304× | 1.245× |
| output_copy / 8x | 1.155× | 1.726× | 1.734× | 1.473× | 1.415× |
| uniform_clip / 1x | 1.053× | 1.057× | 1.061× | 1.092× | 1.046× |
| uniform_clip / 2x | 1.177× | 1.239× | 1.257× | 1.269× | 1.154× |
| uniform_clip / 4x | 1.186× | 1.391× | 1.396× | 1.345× | 1.244× |
| uniform_clip / 8x | 1.178× | 1.683× | 1.685× | 1.477× | 1.411× |

The JSON retains every fixed-factor comparison, per-block medians and pair minima/maxima. The two finalists were selected by the tournament aggregate, with all five profiles and both block sizes weighted equally. Differences this small do not establish a universally fastest candidate.

All 110 tournament and 80 final same-factor screens pass; the cohorts overlap. Twenty 1× records are word-exact to the same-topology fixed baseline. This does not establish fidelity improvement over 1×. The [long-reference comparison](../agents/086/result.json) remains adverse on three profiles.

## Observed callback tails

| Candidate | p99 wall, µs | Observed max wall, µs |
| --- | ---: | ---: |
| current_auto | 59.09 | 131.83 |
| knee_hoist | 31.05 | 49.08 |
| bounded_proxy | 35.63 | 56.92 |
| uniform_clip | 29.08 | 43.58 |
| output_copy | 32.67 | 101.42 |
| fixed8 | 60.25 | 73.75 |
| fixed1 | 20.04 | 28.79 |

Seven serial captures of 1500 callbacks at 128 frames, using the same continuous warmup/schedule. Raw local vectors are hashed; disposable output audio was removed. One capture per library is not paired speed evidence or an MPC deadline guarantee. Fixed1 is a cost baseline and is intentionally not required to match fixed8. Earlier six-library tails remain in callback-final-first.json.

### Retained records

[Final summary](results/final-summary.json) · [All 400 paired comparisons](results/final-matrix-cpu.json) · [80 preservation records](results/final-matrix-quality.json) · [Tournament pairs](results/tournament-cpu.json) · [Tournament ranking](results/tournament-ranking.json) · [Callback tails](results/callback-final.json)
