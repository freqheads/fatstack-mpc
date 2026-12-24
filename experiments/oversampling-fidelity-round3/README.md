# Oversampling fidelity and CPU: third 100-agent study

This study is complete. It fixes a real gain-scheduling error in the experimental oversampling path and improves the original cohort's captured-clipper reference results. **The combined goal of transparent higher quality at CPU close to released 1× is not established.** The sparse implementation is slower than CMSIS, and important fidelity and sample-rate limits remain.

The preceding study was merged and pushed to main at `9f81d36c9c9291137cb7ff6d6f969348db26d1d2` before this round. This round stays on `codex/oversampling-fidelity-round3`. Production code, UI, dependency pins and the installed MPC plugin are unchanged; nothing was released or installed.

One new coordinator and 99 distinct new children completed the work, excluding root. The [frozen assignments](tasks.json) comprise 35 changed-mechanism tasks, 59 replications/falsifications/audits, five preparation/baseline tasks and one coordinator. These are 100 actual agents, not 100 independent algorithms or listening trials. [Launch records](agents/100/launches.json) and [acceptance review](agents/100/ACCEPTANCE.md) retain the accounting.

## What changed in the prototypes

- A new Float32 FIR pair uses a provisional 20–28 kHz guardband at 48 kHz. It improves the original diagnostic cohort against the same longer clipper reference used previously. This is a changed response target, not an approved hearing limit or old-filter equivalence claim.
- A past-only controller, one-pass observations and stable-linear permits remove the tested island lookahead leak. A certified native-rate path avoids FIR work on suitable spans. The controller currently chooses native processing or the selected ceiling; it does **not** yet establish an optimal intermediate 2×/4×/8× selector.
- [Worker087's preserved traces](agents/087/result.json) isolate a real fault: FIR ringing can be nonzero while the delayed native post-gain node was asleep. Reusing its activity flag skipped a fixed 0.1 dB gain step depending on callback size. [Two new derivatives](coordinator/results/post-gain.json) apply that gain to every real FIR output. Both pass all 40 tested 48 kHz signed-impulse/burst partition comparisons, retain exact tested 1× and default output, and pass 33 strict prefix checks each. The 44.1 kHz upstream failures remain.
- Reusable Hermite, FIR, window and sparse mechanisms live in private DSP Lab proposals. The new sparse form uses contiguous phase-lane updates, mirrored histories and incremental validity counts. It preserves its parent outputs but loses the native CPU comparison. It is retained as negative evidence, not the preferred backend.

## Measured native processing cost

The final campaign retains **580 paired comparisons and 2,140 alternating pairs**: a 40-comparison checkpoint, a 400-comparison all-factor matrix, and 140 comparisons on all seven newly frozen duty profiles. Baselines include the actual released 1× artifact and each candidate's matching optimized fixed 1×/2×/4×/8× implementation; these fixed references are not the released full-core oversampling paths.

The table shows median paired CPU ratios versus released 1× at selected 8×. Ranges span 128- and 511-frame callbacks, with four pairs per primary comparison. They are not confidence intervals.

| Corrected candidate | Quiet bass | Busy transients | Quiet to hot | Silence/wake | Mono hot |
| --- | ---: | ---: | ---: | ---: | ---: |
| CMSIS | 1.083–1.106× | 1.748–1.811× | 1.768–1.801× | 1.425–1.442× | 1.488–1.507× |
| Contiguous sparse | 1.079–1.080× | 2.314–2.377× | 2.416–2.484× | 1.737–1.758× | 1.835–1.852× |

On driven stereo, the corrected CMSIS candidate costs about 1.36–1.38× at selected 2× and 1.49–1.52× at selected 4×. Even its experimental selected-1× path costs 1.045–1.095× across the original cohort, so plumbing overhead also needs attention.

The fresh duty profiles expose a further limit: CMSIS ratios range from 1.070–1.879×, including 1.796–1.879× on the nominally sparse-hot input. Input duty is not executed-factor duty. Sparse ratios range from 1.068–2.711×. All 80 primary consistency screens pass; the fresh set passes 20/28 at 8×, with sustained-quiet and replay-island failures retained in both cold and warm checks. Cheaper processing is not treated as proof of equal fidelity.

These are **native host-processing measurements**, not isolated plugin cycles or MPC utilization. The clocked `Run.process` includes host input packing/peak scanning, plugin processing and mode accounting. Setup, output interleaving and UI/application work are excluded; no overhead is subtracted. Native wrapper recipes explicitly disable implicit contraction and fast math; SDK-default ARM contraction is separate evidence. Only this campaign's work was held quiet. See the [scope receipt](coordinator/results/cost-scope.json), [complete summary](coordinator/results/final-summary.json) and retained raw pairs.

Both corrected candidates pass the original warm callback waveform checks. The 30,000 recorded callback observations retain quantiles and replay events, including a 185 µs observed maximum for CMSIS at 511 frames. These single captures do not establish paired tail speedups, worst-case execution time or MPC deadlines.

## Fidelity evidence and remaining limits

Against the same qualified captured-clipper projection used in round two, the corrected candidates have these RMS error improvements over 1×:

| Original diagnostic input | Selected 2× | Selected 8× |
| --- | ---: | ---: |
| Quiet bass | 0.00 dB | 0.00 dB |
| Busy transients | +7.46 dB | +8.05 dB |
| Quiet to hot | +5.89 dB | +6.01 dB |
| Silence/wake | +2.70 dB | +2.70 dB |

Positive means less reference error; quiet bass uses native processing. [Complete records](coordinator/results/post-reference.json) retain raw comparisons and the predeclared 96-frame analytical padding against the longer reference. Nothing is gain-fitted, normalized or trimmed. This reference retains upstream aliases and uses captured controls/postgain; it is not a full-plugin oracle, an Auto Gain oracle or a listening score. Delay-mismatched raw error can reward attenuation, as the [negative controls](agents/074/result.json) demonstrate.

The prospective holdout locks eight candidate families, all input bytes and exact host controls before any outputs. It completes **11,640 records** across 30 frozen inputs, three modes, four factors and four callback sizes. Both default and adaptive 1× are word-exact to the release in all 960 comparisons per route. Same-kernel consistency passes 3,780/3,840 comparisons: 60 failures remain in the 8 kHz Color case, including 12 for each corrected candidate. Worst residuals are −40.45 dBFS RMS and −24.34 dBFS peak. These failures and the separate intentional legacy-response differences are not hidden or reclassified as listening passes. [Holdout evidence](agents/097/README.md) keeps that distinction.

Other material limits remain:

- The normalized passband ends at 18.375 kHz at 44.1 kHz; measured 20 kHz loss is about 2.26 dB. Fullband, biased-HF and desired-component failures remain.
- Released-core high-pass startup can depend on callback partitions at 44.1 kHz. The FIR post-gain correction addresses a separate 48 kHz fault. It does not repair that inherited core behavior.
- No qualified full-chain high-rate reference converges. Physical control clocks and upstream aliases prevent turning the clipper results into a whole-plugin fidelity claim.
- Valid legacy lineages, parameter IDs and preset trim pass the tested compatibility checks. Semantic malformed states can still accept NaN Output or duplicate/unknown IDs; NaN-state audio processing was not attempted. Structural framing checks alone do not prove semantic validation.

## Build evidence and retention

Private wheels and installed headers build the actual consumers, including both corrected adaptive sources with 64 additional word-exact complete-record comparisons. Generic reference, allocation and sanitizer checks include sensitive negative controls; vendor-instrumented checks are distinguished from uninstrumented objects and whole-wrapper tests. Wheel headers and source-archive prose contracts are separate artifacts. Corrected adaptive ARM32 and ARM64 libraries link with unresolved-symbol checks under SDK defaults, but were not executed on the MPC. Reported 32-frame latency and settled dry/Mix checks do not establish universal startup/phase behavior.

[Resources](resources.json), [worker results](agents/100/ACCEPTANCE.md), [source closure](agents/094/result.json), [exact initial lock](agents/097/LOCK.json) and [supplemental host lock](agents/097/HOST-LOCK.json) identify the evidence. The initial timing plan was mistakenly amended after locking; its exact original was restored, the supplemental timing plan is separate, and the [amendment receipt](coordinator/results/measurement-plan-amendment.json) preserves the observed drift. Candidate code and holdout criteria never changed.

All scalar holdout measurements, commands, output hashes and callback observations are retained in [lossless compressed streams](coordinator/results/scalar-archives.json). Their decompressed hashes match the originals. After those checks, [cleanup](coordinator/results/derived-audio-cleanup.json) removed only 11,641 newly generated output arrays, totaling 10.84 GB logical size. Frozen inputs, traces, failures, recipes, binaries and earlier studies remain; generated audio and dense arrays are not committed.

Further work should establish the full-chain reference and actual MPC behavior, then measure controller/native-path overhead before another kernel rewrite. A negative unsafe-input witness could potentially avoid redundant detector work, and a validated native-output cache could potentially avoid recomputation; neither is implemented or claimed to save CPU here. The sparse failures should not be retried without a changed execution mechanism and direct timing. No numerical CPU or audibility acceptance threshold has been approved.
