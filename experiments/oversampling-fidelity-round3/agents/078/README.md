# Worker 078: supplemental HF mixing falsification

Ten fresh complete stereo records cover DC, intended noncrossing biased HF,
hot biased HF, two-tone HF and an abrupt onset/amplitude change at 48 and
44.1 kHz. The frozen plan and input hashes precede all retained output renders;
worker 076's manifest is unchanged. Run `run.py`, then `summarize.py`, using the
campaign Python environment. Local dense records are in
`/private/tmp/fatstack-r3-078/records.npz`.

Actual guardband fixed/adaptive 2×/4×/8× give 12/60 complete analytically
96-frame padded reference screen passes. Raw unaligned results are also
retained. All 30 adaptive-versus-own-fixed screens pass, demonstrating why this
alone does not establish fidelity. All ten captured 1× reconstructions are
word-exact and all ten independent 64×/128× clipper convergence screens pass.

None of the 24 prospective secondary desired 1 kHz difference-component gates
pass. For adaptive 8× two-tone input, its amplitude/phase errors are −0.964 dB /
−0.1067 rad at 48 kHz and −2.093 dB / −1.0044 rad at 44.1 kHz. This is evidence
against dismissing the high-frequency failure as merely a hearing-edge
fundamental. These are finite-window projections with upstream state/products
and leakage; they do not isolate IMD or prove an alias-only error. Folded 2f1
slots are recorded separately and have no alias-exclusive interpretation.

The 44.1 kHz intended DC/noncrossing inputs unexpectedly cross the actual
captured limiter knee. Those two failed witness premises remain explicit;
only their 48 kHz counterparts are actual noncrossing witnesses. No upstream
cause was localized. Exact observer reconstruction does not make the
44.1 kHz cases small-signal qualification.

The reference is a captured-stream clipper projection with its own passband,
near-Nyquist and interpolation limits. It retains upstream aliases. The onset
projection spans an amplitude change and is expressly nonstationary. No
whole-chain, audibility, CPU, hardware, listening or production claim follows.
