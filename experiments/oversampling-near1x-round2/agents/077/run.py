"""Fresh fixed-policy adverse wrapper replication; no timing commands."""
from pathlib import Path
import sys,json,shutil,platform
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r2-077');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as s
# Prospective objective: existing preservation screens; fixed pruning unchanged.
plan={'sample_rate':48000,'frames':16393,'block':37,'factors':[2,4,8],'output_trim_db':[0,12],'controls':[100,93,36],'fixtures':['dc_plus_23731','sparse_highcrest','biased_nearnyquist_bursts'],'normalization':'none','alignment':'none','candidate_change':'none; existing025/026 fixed endpoint pruning'}
write_json(H/'plan.json',plan)
t=signals.time_axis(48000,plan['frames']);active=(t>=.019)&(t<.271)
fixtures={}
a=.37+signals.tone(t,23731,.42);b=-.21+signals.tone(t,23117,.61);fixtures['dc_plus_23731']=signals.stereo(a*active,b*active)
a=signals.normal_noise(.00003,len(t),seed=77031);b=signals.normal_noise(.00003,len(t),seed=77032)
for j,v in [(947,11.),(2281,-7.),(4919,4.),(7683,-15.),(11999,6.)]:a[j]=v;b[j+3]=-v*.71
fixtures['sparse_highcrest']=signals.stereo(a*active,b*active)
a=(.23+signals.tone(t,22673,.68))*active;b=(-.19+signals.tone(t,23903,.49))*active
for lo,hi in [(1523,1599),(4171,4213),(8921,9097)]:a[lo:hi]*=-3.7;b[lo:hi]*=2.9
fixtures['biased_nearnyquist_bursts']=signals.stereo(a,b)
libs={k:Path('/private/tmp/fatstack-r2-'+k+'/manual.dylib') for k in ['001','025','026']}
rows=[];hashes={'recipe':sha256(Path(__file__)),'plan':sha256(H/'plan.json')}
for k,p in libs.items():hashes[k+'_binary']=sha256(p)
for trim,src in [(0,Path('/private/tmp/fatstack-stable-island-final/host')),(12,Path('/private/tmp/fatstack-r2-026/host'))]:
 shutil.copy2(src,O/'host');hashes['host_trim'+str(trim)]=sha256(src)
 for name,x in fixtures.items():
  x=np.asarray(x,dtype=np.float32);xh=__import__('hashlib').sha256(x.tobytes()).hexdigest()
  for f in plan['factors']:
   a,_=s.render(SimpleNamespace(output=O,plugin=libs['001']),x,48000,37,plan['controls'],str(f)+'x')
   for candidate in ['025','026']:
    b,tr=s.render(SimpleNamespace(output=O,plugin=libs[candidate]),x,48000,37,plan['controls'],str(f)+'x');m=s.score(a,b,48000)
    rows.append({'fixture':name,'factor':f,'trim_db':trim,'candidate':candidate,'input_sha256':xh,'reference_sha256':__import__('hashlib').sha256(a.tobytes()).hexdigest(),'output_sha256':__import__('hashlib').sha256(b.tobytes()).hexdigest(),'metrics':m})
prior={}
for k in ['025','026']:
 p=H.parent/k/'result.json';d=json.loads(p.read_text());prior[k]={'report_sha256':sha256(p),'scalar_results':d['scalar_results'],'conclusion':d['conclusion']}
summary={}
for k in ['025','026']:
 q=[v for v in rows if v['candidate']==k];summary[k]={'cases':len(q),'passes':sum(v['metrics']['screen_pass'] for v in q),'worst_rms_dbfs':max(v['metrics']['residual_rms_dbfs'] for v in q),'worst_peak_dbfs':max(v['metrics']['residual_peak_dbfs'] for v in q),'worst_10ms_dbfs':max(v['metrics']['worst_10ms_residual_rms_dbfs'] for v in q)}
r={'worker_id':'077','question':'Short-filter bounds on fresh DC+nearNyquist, maximum Output trim and high-crest inputs','kind':'replication','status':'complete','method':plan,'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-near1x-round2/agents/077/run.py'],'hashes':hashes,'platform':platform.platform(),'scope':'actual full native AppleARM64 SDK-wrapper rendering, static001/025/026 candidate ABI; not actualMPC or current integrated049','scalar_results':summary,'cases':rows,'prior_failures_retained':prior,'conclusion':'Unchanged preservation screens and fixed endpoint policies; fresh adverse failures retained. No promotion or retuning. Peak-bound certificates do not establish RMS/SNR screens.','limits':['No fresh limiter-input/gain instrumentation: interpolation025 bound not claimed independently verified for these inputs. Existing026 conditional postclip bound remains conditional; no universal libm or Float proof.','No CPU timings, listening, hardware, quality-over1x/reference or adaptive transition claims.','AutoGain off, wet1, maximum coreGain+36 and Output0/+12; full startup and tails retained.','Prior sparse zeroMAC nonfinite/overflow semantics gaps remain. No production/shared source edits.']}
write_json(H/'result.json',r);print(json.dumps(summary))
