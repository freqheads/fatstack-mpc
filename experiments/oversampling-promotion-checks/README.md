# Adaptive oversampling promotion checks

The ARM64 exit crash is fixed and the standalone MPC benchmark now completes.
On the actual MPC XL, adaptive processing with an 8× ceiling costs 1.58–2.03×
released 1× CPU across the tested profiles. All 160 renders and 72 functional
checks pass. See the [ARM64 recovery report](arm64-recovery/README.md).

The new conditional limiter reference establishes a measured fidelity improvement
over released 1× on the tested native inputs. Production promotion remains
pending: wanted passband/startup behavior, failure recovery, shared dependency
publication and in-app functional/listening acceptance are not yet qualified.

The user accepts roughly twice released-1× whole-plugin CPU for a first pass;
getting closer to 1× remains the optimization goal. This supersedes the earlier
near-1× requirement without rewriting the fourth study's historical results.
The support-hold candidate is the first-pass candidate under qualification.
The user explicitly accepts the observed MPC range through 2.03× for this first
pass. CPU cost is no longer a promotion blocker; reducing it remains a goal.

## What the new checks establish

| Check | Result | Scope |
| --- | --- | --- |
| Original long-FIR comparisons reproduced | 15/15 scores exact; nine still fail with actual filter drain | Earlier failures retained |
| Failure ablation | Large error persists with clipping bypassed; virtually all linear residual power above 20 kHz | Old length sweep changes filter response |
| New fixed-response reference | All five support 512→1024 and 32×→64× checks pass | Conditional limiter topology |
| Independent SciPy implementation | All five 64× outputs word-exact to C++; 64×→128× passes | Implementation and rate checks |
| Actual wrapper on original four inputs | All four improve over released 1× | 48 kHz, held controls |
| Rate/Color-event stress panel | All 16 improve against converged conditional reference | 8/44.1/48/96 kHz, callbacks 128/511 |
| Reference-observer anchors | 48/48 complete 1× outputs word-exact | Release, adaptive and fixed controls |
| Current adaptive/fixed target builds | Four ARM32/ARM64 libraries strictly link | Linking only |
| Actual MPC standalone execution | Exit crash fixed;160 renders and 72 functional checks pass | Standalone ARM64, not in-app acceptance |
| Actual MPC CPU | 64 comparisons/256 pairs;1.58–2.03× released 1× | About 2× first-pass budget, no near-1× claim |
| Frozen source/binary identities | 57 source/transport and four candidate hashes match | Original fourth-study identities |
| Root infrastructure suite | Six pass | Not candidate DSP qualification |

At an 8× ceiling, RMS error versus the new reference improves by 7.261 dB on
original driven transients and 5.145 dB on quiet-to-hot material. The two quieter
original inputs improve by 1.380/1.822 dB. The separate retained rate/event panel
improves by 1.631–28.815 dB across its 16 cases, with declared reference-rate
follow-up for the two 44.1 kHz event cases. These are error reductions, not gain
boosts, similarity percentages or listening results. Counts overlap; do not sum
them into independent trials.

The candidate does not match the high-rate reference exactly. Original driven
cases still fail the strict matching screen. The established result is improved
limiter-path fidelity over 1×, not a full-chain ideal-quality or inaudibility claim.

## Why the old reference failed

[Actual-tail checks](reference-result.json) ruled out final zero padding as the
cause. The old Blackman window changes width with support, so increasing length
changes the near-Nyquist response. [Ablations](reference-ablation/README.md)
localize that problem independently of clipping. A [fixed-width Gaussian/sinc
reference](fixed-response-reference/README.md) converges while retaining a fixed
intended response. This changes the reference policy prospectively, not the
candidate or its acceptance gates. The full-chain high-rate oracle remains
unqualified; the new reference deliberately retains the actual upstream graph.

The [rate/event panel](rate-panel/README.md) retains its missing-import failure
and rejected proxy-waveform observer. The corrected isolated observer restores
the canonical clip calculation, then requires complete word-exact release/1×
anchors before interpreting any reference score. Two lower-rate reference peak
failures remain alongside passing 128×→256× follow-up checks.

## Remaining promotion gates

1. Qualify wanted response and startup behavior. Inherited 44.1 kHz high-pass
   startup partition dependence remains, and the current filter pair is about
   −2.24 dB at 20 kHz at that rate, failing the historical 0.1 dB passband gate.
   A measured error improvement against a tapered reference does not waive it.
2. Complete candidate-specific lifecycle/state/failure-recovery qualification.
   Earlier nonfinite restore observations and configure-allocation limits are
   not a complete recovery guarantee. Reusable fixes belong in DSP Lab.
3. Publish/qualify the required shared DSP Lab components and integrate an
   immutable pin before production promotion. Private wheel/header qualification
   is not a published consumer dependency.
4. Execute the exact candidate on the actual MPC, measure whole-plugin cost
   against released 1× under the approximate 2× budget, then complete in-app
   functional/listening acceptance. The [28.1 MiB standalone benchmark payload](device-benchmark/README.md)
   initially exposed an exit crash. The [repair and complete rerun](arm64-recovery/README.md)
   resolve that blocker:160 renders,72 functional checks and 64 CPU comparisons
   pass. The installed plugin remains untouched; in-app acceptance is pending.

## Evidence and current boundaries

- [Initial prospective plan](reference-plan.json), [runner](reference_check.py),
  [results](reference-result.json), [identity checks](identity-check.json).
- [Reference diagnosis](reference-ablation/README.md),
  [conditional reference and independent implementation](fixed-response-reference/README.md).
- [Rate/event qualification and retained failures](rate-panel/README.md).
- [Target compile/link receipts](target-builds/README.md),
  [initial device failure](device-benchmark/README.md),
  [ARM64 repair and completed benchmark](arm64-recovery/README.md).

No production source, defaults, pins, UI, installation or device state changed.
No merge, push, release or restart occurred. Standalone MPC execution failed
initially failed and subsequently passes after the documented repair. Generated audio,
dense arrays and native binaries remain outside Git. The initial actual-tail
command timed out before a plan or capture was produced; its successful fresh
retry reproduced all original scores, as recorded in the reference report.
