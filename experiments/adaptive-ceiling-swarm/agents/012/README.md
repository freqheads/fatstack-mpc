# Worker012: transient versus stationary-spur audit

Three 48kHz transient-train records and one coherent high tone were rendered
through current-topology fixed1x/2x/4x/8x, Auto and exploratory128x. Complete
records, declared latency and unchanged engineering screens are retained in
`result.json`; `audit.py` reproduces this bounded measurement without timings.

No contradictory factor ranking appeared: every whole-record, 10ms attack and
stationary folded-spur ranking favored8x=Auto, then4x,2x,1x. This negative
finding is retained rather than searching until a reversal appears. Auto was
sample-identical to8x in these records; this panel does not establish benefit
from an actual low-factor residence or transition.

Attack residuals were substantially higher than whole-record averages. For the
hot standard transient,8x-versus128x measured -63.84dBFS whole-record RMS but
-46.35dBFS worst selected10ms attack RMS. Fixed4x measured -53.62/-35.54dBFS;
fixed2x -43.04/-25.91dBFS. These records expose temporal dilution even without
a ranking reversal. Complete-record worst10ms/peak gates remain in the report.

The high-tone folded-order energy was -11.24/-27.77/-38.70/-57.53dBFS for
1x/2x/4x/8x and -81.74dBFS for128x. Those are selected left-channel stationary
spurs, including shared base-rate nonlinear behavior, rather than total alias
power. The high-rate reference shares finite FIR support and base-rate core
dynamics: these numbers do not certify absolute fidelity, audibility or
character. No listening, CPU, device execution or production change occurred.
