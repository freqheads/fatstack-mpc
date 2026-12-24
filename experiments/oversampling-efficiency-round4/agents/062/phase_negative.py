"""Supplemental named negative input check, no candidate processing."""
from pathlib import Path
import importlib.util,json,datetime
import numpy as np
from dsp_lab import signals,provenance
HERE=Path(__file__).resolve().parent
recipe=HERE.parent/'059/recipe.py'
spec=importlib.util.spec_from_file_location('r059',recipe);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[]
for rate in m.RATES:
 x,_=m.workload(rate);wrong=x.copy()
 for start,width in m.HOT_WINDOWS:
  t=signals.time_axis(rate,width)
  ys=[]
  for fs in m.FRACTIONS:
   y=signals.tone(t,fs[0]*(rate/2),m.AMPLITUDES[0])
   for f,a in zip(fs[1:],m.AMPLITUDES[1:]):y=y+signals.tone(t,f*(rate/2),a)
   ys.append(y*5.)
  wrong[start:start+width]=signals.stereo(*ys)
 count=int(np.count_nonzero(x.view('<u4')!=wrong.view('<u4')));assert count>0
 rows.append(dict(rate=rate,phase_reset_negative_word_differences=count))
provenance.write_json(HERE/'phase-negative.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_sha256=provenance.sha256(__file__),recipe_sha256=provenance.sha256(recipe),source_input_contract='Original frozen059 global phase starts at sample0; negative restarts phase at each hot window.',cases=rows,candidate_outputs_rendered=0,retained_audio_files=0))
print(json.dumps(rows))
