import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,'/private/tmp/fatstack-r3-013/dsp-lab/src')
from dsp_lab.moment_fir import moment_lowpass
from dsp_lab.provenance import sha256
h,info=moment_lowpass(257,8,20/48,28/48)
assert np.array_equal(h,h[::-1]);assert abs(h.sum()-1)<1e-12
assert max(abs((np.linspace(-1,1,257)**o)@h) for o in (2,4))<1e-12
try:moment_lowpass(256,8,20/48,28/48)
except ValueError:pass
else:raise AssertionError('invalid taps accepted')
here=Path(__file__).resolve().parent
(here/'behavioral-contracts.json').write_text(json.dumps({'assertions_passed':4,'solver':info,'source_sha256':sha256('/private/tmp/fatstack-r3-013/dsp-lab/src/dsp_lab/moment_fir.py')},indent=2))
