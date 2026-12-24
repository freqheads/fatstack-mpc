Private DSP Lab proposal: `CallbackEnvelope` (reconstruct with dsp-lab.patch).

`begin(peak, knee)` resets eligibility from a peak bound across BOTH stereo
channels and the minimum knee of the complete retained dependency history.
Values use normalized limiter amplitude. It must execute at every host callback
boundary, including short callbacks; resetting on lifecycle changes is mandatory.

`observe(left,right,knees,n)` accepts n freshly computed current-chunk samples,
BEFORE selecting/running a cheap route. It accumulates absolute stereo maximum
and knee minimum; it never consumes uncomputed future callback data. The pointers
must reference at least n elements. No allocations or exceptions. Object state
is single-owner, not thread safe. Finite inputs and 0<knee<=1 are required for
eligibility; invalid data rejects eligibility until begin. Capacity is constant.

`eligible(l1,margin=.98)` requires l1>=1 to upper-bound EVERY relevant
interpolation phase's absolute coefficient sum (including numerical safety).
The margin must be finite in (0,1]. It has zero signal latency; only the history
scan is amortized. Per-chunk extrema work, hold time, replay, smoothing, controls,
full filter precision and transition guards remain necessary. No whole-callback
cached permission is valid without further independent bounds.

Existing automatic() already computes current limiter samples only in core
chunks up to64. begin() currently runs at host callback start, so raw host-input
prescans cannot substitute for post-compressor/input-drive/knee extrema.
To integrate: begin history bound once; observe each core chunk; apply existing
safeFrames/route logic using eligible(). Do not move the root's existing knee
render hoist or change output latency. Reset graph/rate/control lifecycle state.

Runnable test: use the pinned experiment Python on run.py. It reconstructs the
private header when absent. Native logical/softClip primitive checks only;
2200 observations cover callback37/128/511 with antiphase samples and changing
knees. The frozen-first-chunk proposal fails both late knee and late attack
witnesses. Retained clip errors are base primitive differences, not full-wrapper
waveform metrics or thresholds. Further wrapper preservation and quiet-window
CPU tests are required before deciding whether reduced history scanning helps.
