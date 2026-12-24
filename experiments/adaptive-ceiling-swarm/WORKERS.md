# Worker results

These are distinct work packages. Counts do not represent independent algorithms,
nonoverlapping test cases or listening trials. Statuses retain each worker’s wording.

| Worker | Family | Question | Recorded status |
| --- | --- | --- | --- |
| [001](agents/001/result.json) | reference | Converged32x/64x limiter reference with an independent nonlinear analytic check | unclassified_report |
| [002](agents/002/result.json) | cpu | Direct Auto-on versus current fixed1x/2x/4x/8x CPU and cost accounting | measured_by_coordinator_in_serial_window |
| [003](agents/003/result.json) | ceilings | Ceiling-aware controller and versioned-state feasibility | correctness_variant_pass_state_integration_blocked |
| [004](agents/004/result.json) | metrics | Can full-record residual conceal coherent folded alias energy? Demonstrate harmonic/spur accounting on actual plugin tones | measured |
| [005](agents/005/result.json) | reference | Extend to128x and validate64-to128 reference convergence without changing acceptance gates | measured |
| [006](agents/006/result.json) | reference | Independent linear-region reference invariance at all factors and near Nyquist | measured |
| [007](agents/007/result.json) | reference | Distinguish compressor-generated alias from clipper alias in limiter-only topology | measured |
| [008](agents/008/result.json) | reference | Measure reference startup and knee-automation convergence separately while retaining full records | measured |
| [009](agents/009/result.json) | reference | Validate phase/group-delay matching of1x/2x/4x/8x/high reference without fitted alignment | measured |
| [010](agents/010/result.json) | reference | Validate input levels, readbacks and normalization against analytic clipping/no-clipping predictions | measured |
| [011](agents/011/result.json) | reference | Measure factor-versus-reference alias benefit on inharmonic two-tone intermodulation | measured |
| [012](agents/012/result.json) | reference | Evaluate broadband transient error versus tonal-alias metrics and expose contradictory rankings | measured |
| [013](agents/013/result.json) | reference | Determine whether fixed8x is sufficient versus higher-rate convergence in demanding cases | measured |
| [014](agents/014/result.json) | cheap_path | Fused base-rate linear FIR equivalent to linear oversampling, preserving32-frame delay | implemented_and_tested |
| [015](agents/015/result.json) | cheap_path | Symmetric convolution candidate using shared DSP Lab mechanisms; compare correctness and operation counts | implemented_and_tested |
| [016](agents/016/result.json) | cheap_path | Certified low-band1x bypass: quantify failure against ceiling filters instead of assuming transparency | implemented_and_tested |
| [017](agents/017/result.json) | cheap_path | Bounded FIR endpoint pruning with explicit preserved delay and retained error budget | implemented_and_tested |
| [018](agents/018/result.json) | cheap_path | Exact zero-tap/sparse-phase skipping without epsilon pruning | measured |
| [019](agents/019/result.json) | cheap_path | Float32 FIR storage/arithmetic candidate versus released f64; retain failures | implemented_and_tested |
| [020](agents/020/result.json) | cheap_path | Cascaded2x half-band architecture feasibility with fixed32-frame latency and same-reference scoring | measured |
| [021](agents/021/result.json) | cheap_path | Stereo-lane FIR batching feasibility using existing generic kernels and exact arithmetic | implemented_and_tested |
| [022](agents/022/result.json) | cheap_path | Reduce detector scan cadence with a safety certificate covering skipped samples | implemented_and_tested |
| [023](agents/023/result.json) | cheap_path | Monotonic history-peak maintenance candidate with correct expiry and no stale certificates | implemented_and_tested |
| [024](agents/024/result.json) | cheap_path | First-order analytic antiderivative soft-clipping candidate including frequency/latency error | implemented_and_tested |
| [025](agents/025/result.json) | cheap_path | Antiderivative processing of nonlinear residual only; test linear-path preservation | implemented_and_tested |
| [026](agents/026/result.json) | controller | A2x ceiling must never exceed2x under cold start, wakes and unsafe inputs | implemented_and_tested |
| [027](agents/027/result.json) | controller | A4x ceiling safely promotes2x-to4x before clipping with no8x processing | implemented_and_tested |
| [028](agents/028/result.json) | controller | A8x ceiling chooses4x for mild nonlinear cases only if higher-reference fidelity holds | measured |
| [029](agents/029/result.json) | controller | Actual limiter-input curvature predicts needed factor better than input-spectrum alone | measured |
| [030](agents/030/result.json) | controller | Derivative/slew criterion against actual aliased output; identify false-safe cases | measured |
| [031](agents/031/result.json) | controller | Bound-based selection with a filtered1x linear branch rather than permanent2x minimum | implemented_and_tested |
| [032](agents/032/result.json) | controller | Peak-envelope bound versus exact phase-L1 certificate, with adversarial impulses | implemented_and_tested |
| [033](agents/033/result.json) | controller | Power/crest-factor selector versus peak-only certificate on transient material | measured |
| [034](agents/034/result.json) | controller | Knee-aware prediction under rapid Color automation and parameter smoothing | measured |
| [035](agents/035/result.json) | controller | Lookahead budget available from fixed32-frame path; avoid hidden added latency | measured |
| [036](agents/036/result.json) | controller | Rate-aware selection: validated benefit/cost at44.1/48/96/192k, not a factor-only rule | measured |
| [037](agents/037/result.json) | controller | Decision hysteresis based on measured cost and transition frequency, preserving safety | implemented_and_tested |
| [038](agents/038/result.json) | handover | Verify exact64-frame replay versus continuous shadows with new random histories | measured |
| [039](agents/039/result.json) | handover | Determine minimal replay support analytically and test63 versus64 boundary | measured |
| [040](agents/040/result.json) | handover | Ring wrap at128 and long runs: stale metadata and input-history hazards | measured |
| [041](agents/041/result.json) | handover | Rapid downward ceiling changes during a fade must suppress above-ceiling old paths | implemented_and_tested |
| [042](agents/042/result.json) | handover | Rapid upward requests during lower-factor fades: restore live versus replayed path | measured |
| [043](agents/043/result.json) | handover | Knee metadata fractional-phase timing under step and ramp automation | implemented_and_tested |
| [044](agents/044/result.json) | handover | Post-gain and Output-trim timing versus limiter audio32-frame group delay | measured |
| [045](agents/045/result.json) | handover | Long silence and interrupted host processing: stale certificates on wake | measured |
| [046](agents/046/result.json) | handover | Save/reload at every fade phase: no persisted transient pointers or wrong modes | measured |
| [047](agents/047/result.json) | handover | Real sample-rate changes while fading: preserve path alignment and stale-bound handling | implemented_and_tested |
| [048](agents/048/result.json) | handover | Capacity growth and callbacks1/37/511/1024 during a handover | implemented_and_tested |
| [049](agents/049/result.json) | handover | Interleaved multiple instances: no state or certificate leakage | implemented_and_tested |
| [050](agents/050/result.json) | state | Existing released chunks lacking adaptive marker retain fixed-factor interpretation | implemented_and_tested |
| [051](agents/051/result.json) | state | New instances default to adaptive selected ceiling without extra user-facing toggle | implemented_and_tested |
| [052](agents/052/result.json) | state | Legacy automation cannot silently opt an old project into new topology | implemented_and_tested |
| [053](agents/053/result.json) | state | Versioned extra-state roundtrip with17 stable parameter IDs and preset defaults | measured |
| [054](agents/054/result.json) | state | Malformed/truncated/unknown future state markers fail safely without false migration | measured |
| [055](agents/055/result.json) | state | Factory programs in legacy versus new instances: separate topology-version intent | measured |
| [056](agents/056/result.json) | state | Output preservation and Mix/AutoGain restore under adaptive ceiling state | measured |
| [057](agents/057/result.json) | state | Bypass/suspend/resume preserve ceiling and intended graph identity | implemented_and_tested |
| [058](agents/058/result.json) | state | Cross-version saved-state protocol audit with actual SDK save/load hooks | measured |
| [059](agents/059/result.json) | state | UI-independent ceiling readback and actual factor trace remain unambiguous | implemented_and_tested |
| [060](agents/060/result.json) | stress | DC plus near-Nyquist tone and strong Gain: finite output and false-safe detection | implemented_and_tested |
| [061](agents/061/result.json) | stress | Full-scale single-sample impulse after long quiet certificate | implemented_and_tested |
| [062](agents/062/result.json) | stress | Alternating full-scale samples and harsh polarity transitions | implemented_and_tested |
| [063](agents/063/result.json) | stress | Unequal and antiphase stereo attacks: no mono detector cancellation | implemented_and_tested |
| [064](agents/064/result.json) | stress | Denormals, signed zero and floating-point environment effects | implemented_and_tested |
| [065](agents/065/result.json) | stress | NaN/Inf and huge finite inputs: preserve explicit finite-input boundary | implemented_and_tested |
| [066](agents/066/result.json) | stress | Near-silent signals around gate thresholds and AutoGain energy floors | implemented_and_tested |
| [067](agents/067/result.json) | stress | Highly correlated multitones around half-Nyquist and fold frequencies | implemented_and_tested |
| [068](agents/068/result.json) | stress | Simultaneous Gain/Fatness/Color/Output changes at exact block boundaries | implemented_and_tested |
| [069](agents/069/result.json) | stress | Stress at8k and384k host rates: define supported-domain limits honestly | implemented_and_tested |
| [070](agents/070/result.json) | ceilings | Explicit1x selection disables adaptation/detector and retains exact original audio | implemented_and_tested |
| [071](agents/071/result.json) | ceilings | Default adaptive2x behavior versus fixed2x quality, not an8x promise | implemented_and_tested |
| [072](agents/072/result.json) | ceilings | Adaptive4x quality versus fixed4x over quiet-to-hot holdouts | implemented_and_tested |
| [073](agents/073/result.json) | ceilings | Adaptive8x quality versus fixed8x with independently chosen seeds and frequencies | implemented_and_tested |
| [074](agents/074/result.json) | ceilings | Ceiling reductions synchronized with parameter automation in non-power-of-two blocks | implemented_and_tested |
| [075](agents/075/result.json) | ceilings | Host parameter text, serialized value and effective factor consistency audit | implemented_and_tested |
| [076](agents/076/result.json) | ceilings | Validate no above-ceiling computation, not merely final output selection | implemented_and_tested |
| [077](agents/077/result.json) | ceilings | Factor1x downshift bandwidth/phase and dry/wet alignment counterexamples | measured |
| [078](agents/078/result.json) | ceilings | Constant latency across every allowed effective-factor pair | measured |
| [079](agents/079/result.json) | ceilings | Legacy full-core graph versus limiter-only fixed factor: quantify migration sound changes | measured |
| [080](agents/080/result.json) | cost | Detector-only cost isolation plan without invalid overhead subtraction; prepare measured adapter | implemented_and_tested |
| [081](agents/081/result.json) | cost | FIR replay worst-callback tail instrumentation with raw callbacks, not batch averages | implemented_and_tested |
| [082](agents/082/result.json) | cost | Control automation cost and hysteresis chatter under repeated risk transitions | implemented_and_tested |
| [083](agents/083/result.json) | cost | Inactive-path CPU work audit: no secretly running8x engine on cheap branch | implemented_and_tested |
| [084](agents/084/result.json) | cost | Off/1x history-maintenance overhead and whether it can be reduced without breaking warmup | implemented_and_tested |
| [085](agents/085/result.json) | cost | Per-instance scratch capacity and bounded-history memory accounting | implemented_and_tested |
| [086](agents/086/result.json) | cost | CPU scaling across32/128/512 callbacks with equivalent sample/event schedules | implemented_and_tested |
| [087](agents/087/result.json) | cost | Amortized detector and handover costs over real quiet/hot duty cycles | implemented_and_tested |
| [088](agents/088/result.json) | cost | Clipping-only versus full-core topology CPU comparison must not be mislabeled fidelity-preserving | measured |
| [089](agents/089/result.json) | cost | Evidence needed for actual MPC CPU/deadline experiment; produce bounded replayable device plan, no execution | analysis_only |
| [090](agents/090/result.json) | independent | Reproduce one previous failure and demonstrate corrected state handover on an unseen case | implemented_and_tested |
| [091](agents/091/result.json) | independent | Independent source-to-binary provenance audit, including CMSIS objects and DSP Lab pin | measured |
| [092](agents/092/result.json) | independent | Numerical gates versus actual audibility: prepare concealed listening protocol without invented results | analysis_only |
| [093](agents/093/result.json) | independent | Assess missing representative program material and define authorized test cohort, no downloads or composition | analysis_only |
| [094](agents/094/result.json) | independent | Verify no sample, transient, channel or failure exclusions in current quality scoring | implemented_and_tested |
| [095](agents/095/result.json) | independent | Audit Float rounding/normalization and effect of alignment fitting on claimed results | measured |
| [096](agents/096/result.json) | independent | Reference/model limitations: what improvement-over1x is and is not demonstrated | measured |
| [097](agents/097/result.json) | independent | Try adversarial sequence designed to falsify linear certificate under current-phase interpolation | implemented_and_tested |
| [098](agents/098/result.json) | independent | Allocation/lock/I-O audit of actual processing path and practical instrumentation requirements | measured |
| [099](agents/099/result.json) | independent | Check default builds remain byte-audio-equivalent with experimental code compiled out | measured |
| [100](agents/100/result.json) | independent | Independent acceptance audit: quality-over1x, total CPU-near1x, ceiling/state, hardware/listening; identify blockers | measured |
