# Stable oversampling and conservative automatic selection

The opt-in prototype keeps the legacy filters, compressor and control clocks at
host rate and oversamples the final memoryless soft clipper. It preserves
released 1× output and replaces full nonlinear-engine resets with bounded FIR
history replay. The production build, release, UI and device installation are
unchanged. This is a different2×/4×/8× topology, not a sample-preserving upgrade
of released full-core oversampling.

## Current evidence

- All 186 automatic-versus-fixed8× comparisons pass the unchanged engineering
  gates.85 of them actually use2× for part of the signal. The panel includes
  prior diagnostics, new levels/frequencies, near-Nyquist signals, antiphase
  stereo, quiet-to-hot changes, long silence/wake, rates44.1–192 kHz and
  callbacks 1/37/128/511. The reference is fixed8× of this same new topology. The worst measured residual
  is -133.6 dBFS peak and -148.3 dBFS whole-record RMS; these finite-panel
  measurements do not certify universal inaudibility.
- All 208 compatibility/handover cases pass across 6,815,744 Float words,
  with zero unequal words. The cohorts compare the default build to released 1.3,
  opt-in Off/1× to released 1×, finite-history replay to continuously running
  shadows, and the automatic controller's replay to its continuous shadows.
  They include rapid requests, Output trim, Gain/Color/Fatness automation,
  Mix/Auto Gain, NaN/infinite inputs, state reloads, capacity changes and
  real/same-rate notifications. The same 208 cases pass with C++ sanitizers.
- Actual SDK native, ARM32 and ARM64 builds pass, as do the SDK validator and
  all 18 native host checks. The SDK-built native automatic library matches the
  independent native build exactly in 24 further cases.

These are technical results, not controlled listening acceptance, ARM execution
or an MPC callback/deadline measurement. The core compressor remains at host
rate; only the clipper is oversampled. The highest8× factor is a comparison
reference, not proof of alias-free or universally optimal sound.

## Measured CPU cost

Six native Mac ARM64 scenarios at 48 kHz stereo and 128-frame callbacks; four
alternating A/B, B/A pairs per comparison. Timings include the controller,
copying, FIR replay and crossfades. Every exact benchmark input also passes the
same waveform screen against fixed 8× of this topology. No builds or waveform
renders overlap the measured phase; other machine activity is not excluded.

| Input | Auto CPU saving versus this topology's fixed 8× |
| --- | ---: |
| Quiet bass | 51.2% |
| Quiet full-band noise | 54.6% |
| Quiet-to-hot changes | 20.4% |
| Silence and wake | 35.0% |
| Strong bass, retaining 8× | -0.2% |
| Wide noise, retaining 8× | -0.8% |

Negative savings mean overhead. The separate Off comparison to released 1×
ranges from 2.8% slower to 1.4% faster across these scenarios; retaining history
has a small measured cost even when oversampling is disabled. These are native
processing-time comparisons, not MPC CPU-meter percentages or worst-case
callback guarantees. The much larger 57–82% savings versus *released full-core
8×* are retained in the raw records, but that comparison changes topology and
must not be described as a transparent optimization of released 8×.

[Summary](results/summary.json) · [waveform scores](results/auto-quality.json) ·
[exact contracts](results/contracts.json) · [sanitized contracts](results/sanitized-contracts.json) ·
[paired CPU records](results/cpu.json) · [Off CPU records](results/cpu-off.json) ·
[actual SDK native comparison](results/sdk-native-check.json) ·
[build provenance](results/build.json).

## Design

A compile-only observer takes the core's actual limiter input, knee and final
legacy output without changing its graph or state. The wrapper's shared core
therefore follows the released 1× tonal/dynamics path at every factor. The 1×
output uses its original32-frame alignment. Oversampled paths use the same
32-frame FIR group delay and delay knee/post-stage metadata accordingly.

DSP Lab's `PolyphaseFirF64` and `CmsisFirF64`/`FirF64` own the resampling math and
storage. Fatstack retains filter design, routing, parameter timing and policy.
Only the clipper/FIRs differ between factors, so replaying at most 64 past base
frames reconstructs their finite signal history. A 128-frame record also covers
the delayed knee and post-gain metadata. Replay happens before current writes
can replace that history. Mode requests are serialized during 512-frame fades.
No heap allocation, coefficient construction or nonlinear-core reset occurs in
this processing path; prepared scratch grows in host setup, outside processing.
The continuously running shadows are measurement-only and are not the cheap
candidate.

The conservative automatic profile selects **2× or8×**; it does not yet choose4×
automatically. It uses the actual limiter input, rather than predicting nonlinear
activity from Color or the input spectrum alone:

1. Setup computes the maximum interpolation-phase tap absolute sum across all
   supported factors. Recent80-frame stereo peak times this bound must stay
   below 98% of the minimum knee, including the entire current core chunk.
2. Hold that linear-region certificate for 250 ms before falling to2×. Both modes
   still include the anti-alias filters; their linear responses must pass the
   measured complete-record gate.
3. When new nonlinear activity is possible, restore8× before rendering the
   current chunk. The old lower-rate path was allowed only in the certified
   linear region, so a512-frame lower-factor fade is not carried through the
   new nonlinear onset. Restore the live8× path if available, or replay its
   finite history. This adds no lookahead beyond the current supplied callback
   and keeps the declared32-frame latency.

This is deliberately conservative. It can miss opportunities to save CPU, and
does not prove its chosen factor is mathematically optimal. A future spectral
or distortion-error policy must retain the same safety and listening gates.

## Numerical screens and limits

Primary waveform scores retain every original stereo Float value, including
startup, automation, silence and tails. There is no fitted delay/gain, alignment,
normalization, DC removal or sample omission. The unchanged engineering gates
are residual RMS ≤ -70 dBFS, peak ≤ -45 dBFS, worst10 ms RMS ≤ -55 dBFS and SNR ≥ 60dB for
references above -80 dBFS. These are conservative engineering choices, not human
hearing thresholds. Reused inputs/references and sanitizer reruns do not count
as independent listening trials.

The preceding input-spectrum/Color/combined rules were rerun on the new topology
before adding the conservative controller. The combined rule improved from
66/96 to 94/96 screening passes, but remained 18/24 on the change-heavy panel;
it is still rejected. The new actual-limiter-input policy was declared separately
in [AUTO-PLAN.json](AUTO-PLAN.json), without changing the waveform gates.

The initial island implementation incorrectly bypassed clipping while the
base-rate activity gate was asleep. FIR pre-ringing can then precede that gate
and escape clipping. That version is rejected and retained under
`results/rejected-startup-gate`, including a reconstructing patch. The corrected
path always applies the memoryless clip, which is already identity below its
knee. A code review also retained the released finite-input boundary before
adding the callback floor; final contracts explicitly include nonfinite inputs.

The earlier study's rate-cap diagnosis was wrong: the generated MPC header has
already supported 3.072 MHz since before this experiment.96 kHz/8× was within its
range. Its raw scores/timings remain intact; the interpretation is corrected in
[the erratum](../adaptive-oversampling/results/ERRATA.json). Fixed per-sample
compressor clocks and factor-specific nonlinear state were real sources of
whole-core factor dependence. This profile avoids multiplying those clocks;
it does not change legacy host-rate behavior.

## Reproduce and qualify further

Install the repository's immutable DSP Lab pin with analysis extras. Build
explicit native study libraries using `build.py --sdk SDK --cmsis-build JSON
--output FRESH`, where JSON is the native CMSIS object record from the pinned
release recipe. Use `--sanitizers` for C++ memory/undefined-behavior checks;
these builds reuse existing uninstrumented CMSIS C objects, so they are not a
sanitizer qualification of those external C kernels.

Run `check_contracts.py --capture FRESH --released RELEASE_NATIVE`, then
`auto_quality.py --capture FRESH`. All 48/192 kHz outputs have the same declared
32-frame latency. After builds and waveform runs finish, `bench.py --capture
FRESH --released RELEASE_NATIVE` records serial alternating native timing pairs.
Its actual benchmark inputs are also scored against fixed8× of the same topology.
`--off-only` checks the Off cost separately. The controller, copies, replay and
crossfades are included; construction and declared warmup are excluded. No
exclusive machine window or hardware scheduling guarantee is implied.

For a full SDK build without deploying:

```sh
python scripts/build_mpc.py --sdk /absolute/mpc-plugin-builder-sdk \
  --cmsis /absolute/CMSIS-DSP --experimental-auto-oversampling \
  --stage /absolute/fresh-stage/Fatstack
```

`--experimental-limiter-island` instead selects the manually controlled variant.
Omitting both flags retains the released architecture. The current study UI is
unchanged: in the automatic build, parameter 4=0 is Off, and any nonzero request
enables the automatic controller. The old four labels are not a finished Auto UI.
No parameter ID/order, factory-preset default or release version was changed.
Before promotion, prepare a clearly labeled interface, gather authorized real
material and concealed listening trials, and run the exact candidate on MPC
with CPU/deadline and user acceptance checks. Build success is not permission
to install or restart a device.

The earlier pre-boundary CPU pilot is retained separately under
`results/pilot-before-finite-input-boundary`; primary performance conclusions
use the final `results/cpu.json` and `results/cpu-off.json`. No timing pair was
silently selected from the pilot to improve the final headline.

## Next design: an adaptive ceiling

The [maintained follow-up design](DESIGN.md) records the clarified goal:
improve fidelity and character over 1× while keeping total plugin CPU near 1×.
Adaptation should be the default for selected 2×/4×/8× ceilings, with no separate
Adaptive toggle. Existing-project compatibility must be handled internally.
The earlier toggle suggestion is superseded. These ceilings are not implemented
by the present nonzero-request study convention.

Current savings versus fixed 8× and numerical preservation of that same-topology
reference do not prove either quality improvement over 1× or CPU near 1×.
Direct Auto-on comparisons to current fixed 1×/2×/4×, a validated higher-quality
fidelity reference and actual MPC execution remain required. The current 2×/8×
certificate is a starting point, not a permanent minimum-factor decision;
downshifting to 1× needs separate transparency and state tests.
