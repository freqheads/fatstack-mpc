"""Frozen conservative-auto evaluation using shared probes and prior unchanged gates."""
import argparse,json,sys,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import write_json,sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'adaptive-oversampling'))
import run_study as old
p=argparse.ArgumentParser(__doc__);p.add_argument('--capture',type=Path,required=True);a=p.parse_args();rows=[]
def check(name,x,rate,block,controls,events,panel):
 refargs=SimpleNamespace(output=a.capture,plugin=a.capture/'island.dylib')
 candargs=SimpleNamespace(output=a.capture,plugin=a.capture/'auto.dylib')
 ref,_=old.render(refargs,x,rate,block,controls,'8x',events)
 out,trace=old.render(candargs,x,rate,block,controls,'8x',events)
 row={'panel':panel,'probe':name,'rate':rate,'block':block,'controls':controls,'events':events,'source_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'selection':trace,'metrics':old.score(ref,out,rate)};rows.append(row)
 write_json(a.capture/'auto-quality.json',{'status':'running','cases':rows})
 print(panel,name,rate,block,controls,row['metrics']['screen_pass'],trace['actual_mode_frames'],flush=True)
plan=json.loads((Path(old.__file__).parent/'PLAN.json').read_text())
for rate in plan['screen_rates']:
 for name in plan['probes']:
  x=old.fixture(name,rate,plan['probe_seconds'])
  for controls in plan['controls_fatness_color_gain_db']:check(name,x,rate,128,controls,False,'previous_screen')
for rate in plan['screen_rates']:
 for block in (37,511):
  for name in ('bass_sine','high_sine','wide_noise','transient_train'):
   check(name,old.fixture(name,rate,1.5,holdout=True),rate,block,[40,25,-3],True,'previous_holdout')
# Fresh sources/levels/192kHz/block1, declared before looking at this panel.
for rate in (44100,48000,96000,192000):
 t=signals.time_axis(rate,round(rate*1.5));n=len(t)
 for name in ('quiet_bass','near_nyquist','quiet_to_hot','stereo_antiphase'):
  if name=='quiet_bass':x=signals.stereo(signals.tone(t,113.731,.126),signals.tone(t,113.731,-.071))
  elif name=='near_nyquist':x=signals.stereo(signals.tone(t,rate*.48713,.08),signals.tone(t,rate*.46317,.07))
  elif name=='stereo_antiphase':
   v=signals.tone(t,197.731,.07)+signals.tone(t,4319.317,.03);x=signals.stereo(v,-v)
  else:
   v=signals.normal_noise(.015,n,seed=rate+274)+signals.tone(t,127.371,.04)
   v[(t>.531)&(t<1.137)]*=17.3;x=signals.stereo(v,v*.417)
  x[t<.031]=0;x[t>1.37]=0
  for block in (1,37,128,511):check(name,x,rate,block,[30,20,-6],True,'fresh_holdout')
for block in (37,511):
 rate=48000;t=signals.time_axis(rate,round(rate*4.2));v=signals.tone(t,373.173,.07);v[(t>.6)&(t<3.5)]=0
 check('long_silence_wake',signals.stereo(v,-v*.31),rate,block,[55,35,0],True,'fresh_holdout')
write_json(a.capture/'auto-quality.json',{'status':'complete','policy':'AUTO-PLAN.json','plan_sha256':sha256(Path(__file__).with_name('AUTO-PLAN.json')),'same_engineering_gates_not_hearing_thresholds':True,'reference':'same-topology fixed8x limiter island','cases':rows,'passes':sum(r['metrics']['screen_pass'] for r in rows),'cases_using_2x':sum(r['selection']['actual_mode_frames'][1]>0 for r in rows),'passing_cases_using_2x':sum(r['metrics']['screen_pass'] and r['selection']['actual_mode_frames'][1]>0 for r in rows)})
print('complete',len(rows),'passes',sum(r['metrics']['screen_pass'] for r in rows))
