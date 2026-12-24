"""Whole-record fixed-factor topology migration audit; no timings or fitting."""
import sys, hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256, write_json
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
BASE=Path('/private/tmp/fatstack-stable-island-final')
RELEASE=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
ISLAND=BASE/'island.dylib'

def main():
 rows=[];rate=48000;seconds=.8
 for probe in ('bass_sine','two_tone','wide_noise','transient_train'):
  x=study.fixture(probe,rate,seconds,holdout=True)
  for controls in ([30,20,-6],[85,80,9]):
   for factor in (1,2,4,8):
    ys={};traces={}
    for label,lib in [('released_fullcore',RELEASE),('limiter_only',ISLAND)]:
     ys[label],traces[label]=study.render(SimpleNamespace(output=BASE,plugin=lib),x,rate,37,controls,f'{factor}x',False)
    m=study.score(ys['released_fullcore'],ys['limiter_only'],rate)
    rows.append({'probe':probe,'factor':factor,'controls_fatness_color_gain_db':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_sha256':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in ys.items()},'selection':traces,'whole_record':m})
 summary={str(f):{'cases':sum(r['factor']==f for r in rows),'exact_cases':sum(r['factor']==f and r['whole_record']['unequal_float_words']==0 for r in rows),'engineering_screen_passes':sum(r['factor']==f and r['whole_record']['screen_pass'] for r in rows),'residual_rms_dbfs_range':[min(r['whole_record']['residual_rms_dbfs'] for r in rows if r['factor']==f),max(r['whole_record']['residual_rms_dbfs'] for r in rows if r['factor']==f)],'worst_peak_dbfs':max(r['whole_record']['residual_peak_dbfs'] for r in rows if r['factor']==f)} for f in (1,2,4,8)}
 report={'worker_id':'079','question':'Released full-core versus limiter-only fixed-factor migration differences','kind':'experiment','status':'measured','method':{'sample_rate':rate,'callback':37,'seconds':seconds,'events':False,'fixtures':'Existing study holdout=True seeded probes;40ms silence and120ms tail;0.52s level change;stereo opposite polarity .37 ratio. Fresh instances per render.','comparison':'Released1.3.0 native full-core vs current manual limiter-only same requested factor. Complete original record, no delay/gain fitting, normalization, trimming or DC removal.','scores':'Existing run_study.score composes DSP Lab waveform comparison; numerical screens are diagnostics, not audibility thresholds.'},'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/079/migration.py'],'binaries':{str(p):sha256(p) for p in (RELEASE,ISLAND,BASE/'host')},'sources':{str(p):sha256(p) for p in (Path(__file__),ROOT/'experiments/adaptive-oversampling/run_study.py',ROOT/'experiments/stable-oversampling/auto_host.cpp',ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h')},'summary':summary,'cases':rows,'conclusions':'Non1x fixed-factor changes are a different graph and must not silently replace saved full-core settings. Exact1x is checked separately from non1x engineering screens.','limits':['Finite synthetic cohort; no hearing or hardware acceptance.','No timings or CPU savings measured.','Differences include dynamics/control clocks, filter response, nonlinear paths and state; residual is not an isolated alias estimate.','No fitted alignment; same declared32-frame latency does not imply same transfer function.','Does not test saved-project serialization or automation mapping.']}
 write_json(Path(__file__).with_name('result.json'),report)
 print(summary)
if __name__=='__main__':main()
