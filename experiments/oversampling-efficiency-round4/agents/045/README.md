# 045: longer FIR support does not qualify the clipper reference

This independently executed support-length falsification uses the existing captured-clipper recipe at fixed factor 8, extending its Blackman FIR support from 128 to 256 and 512 base frames. Across all five original complete stereo observer records, only 6/15 analytically delay-padded comparisons pass the existing engineering screen. All 15 raw comparisons fail, as expected for different declared delays. No delay or gain was fitted and no original samples were trimmed.

| Record | 128→256 RMS dBFS | 256→512 RMS dBFS | Both pass |
| --- | ---: | ---: | --- |
| Quiet bass | −112.339 | −115.364 | Yes |
| Busy transients | −45.618 | −48.048 | No |
| Quiet to hot | −41.997 | −44.965 | No |
| Silence/wake | −93.189 | −96.378 | Yes |
| Automated | −44.268 | −46.934 | No |

The physical domain is the actual preserved 48 kHz preclip stereo streams and per-frame Float knee, unity captured output gain, and unconditional fixed Float −0.1 dB postgain. Each FIR pair starts from zero state. A support-S pair has S base-frame delay; its interpolated knee follows the inherited n−S/2+phase/factor convention. Analytical comparisons add the exact support difference to the shorter path and zeros at the longer path's end. These are separate from primary raw scores. Half-amplitude, mute and an additional one-base-frame delay are all rejected on every record; all five exact identity controls pass. There are no unexpected control outcomes.

This tests a longer-support axis, distinct from worker 044's full-chain physical-clock retiming. It intentionally retains the inherited recipe, shared FIR arithmetic and Float soft-clip law. Fixed factor 8 is not a demonstrated quadrature limit. Captured upstream aliases remain; support convergence would not independently prove an ideal full-plugin reference. Longer filters also change behavior near the .49 normalized cutoff. The failed rows are not alias-only measures or hearing judgments. The known 44.1 kHz startup and 8 kHz Color failures remain outside this domain and unresolved. Original recorded startup, silence, automation and tails are included; output beyond each original capture's end is not synthesized or claimed qualified.

`PLAN.json` and `LOCK.json` precede output generation. `result.json` retains every comparison and control, commands, input/source/header/output hashes and scalar temporary-record hashes. `reference.cpp` is an unchanged owned copy of the inherited plugin-specific filter recipe; it composes existing DSP Lab FIR/dynamics blocks. A full private DSP Lab tree supplies headers in `/private/tmp/fatstack-r4-045/dsp-lab`. No generic extension or shared checkout edit was needed. No audio/dense outputs survive; arrays were released after each case. The original captures and temporary scalar files are currently available, not promised permanent.

Run once in a fresh owned stage with:

```sh
/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/045/run.py
```

The script refuses to replace its frozen plan. No CPU clocks, Git/network/device operations, production changes, dependency upgrades or background jobs were used. No CPU, MPC, listening or promotion claim follows.
