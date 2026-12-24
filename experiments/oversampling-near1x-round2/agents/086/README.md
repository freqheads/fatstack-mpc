# Actual-stream quality-over-1x diagnostic

Run `run.py` with the campaign interpreter recorded in `result.json`.
The plan was declared before rendering. Generic hosting, waveform metrics,
workspace management and provenance use existing DSP Lab APIs through the
maintained Fatstack adapter. No new generic implementation was necessary.

All five actual compiled candidates (integrated CMSIS/LUT, 043, 041, 059,
bounded proxy) were rendered on the same four original stereo records,
48 kHz, 128-frame callbacks and original controls. Complete records include
startup, attacks, silence and tails. Local raw records and binary/input/source
hashes are retained in `result.json`.

| Input | 1x residual dBFS | Candidate residual dBFS | Improvement over 1x |
| --- | ---: | ---: | ---: |
| Quiet bass | -99.207 | -95.252 | -3.955 dB |
| Busy transients | -26.912 | -28.818 | +1.906 dB |
| Quiet to hot | -25.258 | -25.068 | -0.190 dB |
| Silence/wake | -79.483 | -75.717 | -3.766 dB |

Numbers describe the intentionally different .49-cutoff/support128 reference,
not a hearing threshold or isolated alias measurement. The five candidates
have the same rounded scores in this cohort. All20 old same-factor8x
preservation screens pass. Only5/20 improved-reference screens pass; all are
quiet-bass variants. There is no consistent quality-over-1x result here.

The reference uses actual085limiter streams/knees, with084long64/128 dynamic
convergence retained. This comparison applies original Float postgain and
asserts unity outputgain; the four1x outputs exactly match the captured core
with declared32-frame wrapper delay. This does not independently integrate a
reference into the full SDK or qualify changing AutoGain/Mix/state/gain.

Reference delay128 versus product32 determines96 frames of analytical padding
before rendering: prepend96 zeros to complete candidate, append96 zeros to
complete reference. Raw uncompensated scores are also retained. Nothing is
fitted, normalized, cropped or changed in product latency. The zero-latency
core observer instead requires128 frames, as documented by085.

Shared FIR/softClip implementations permit shared error; convergence is not an
independent ideal-oracle proof. The independent filter recipe/linear checks
remain limited, including adverse Nyquist attenuation and differing phase.
Upstream compressor aliases remain in captured inputs. Busy-transient peak
residual is -2.68 dBFS, quiet-to-hot -5.21 dBFS and silence/wake -32.53 dBFS;
these adverse complete-record results remain failures. No CPU timing, listening,
actual MPC execution, installation or SDK edits were performed.
