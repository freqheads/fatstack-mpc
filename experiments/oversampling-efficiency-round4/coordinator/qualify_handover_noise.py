"""Fatstack live-factor/reset/rate/state-history regression; no clocks or fits."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
import subprocess,json,datetime,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=Path('/private/tmp/fatstack-r4-handover-noise');assert not STAGE.exists();STAGE.mkdir()
candidates={label:Path('/private/tmp/fatstack-r4-transparency-holds')/label for label in ['long','support']}
def fixture(name,rate):
 n=32003;t=signals.time_axis(rate,n);left=signals.tone(t,min(377,rate*.13),.6)+signals.normal_noise(.1,n,seed=240406)
 left[:3000]*=.0002;left[25000:]=0;right=-.63*left
 if name=='quiet-native':left=signals.tone(t,113,.00001);right=left*.79
 elif name=='stereo-divergence':right=left.copy();right[5001:]*=-.37;left[1000:1010]=np.float32(-0.);right[1000:1010]=np.float32(0.);left[29000:29010]=float(np.nextafter(np.float32(0),np.float32(1)))
 elif name=='nonfinite':
  left=left.astype(np.float32);right=right.astype(np.float32);left[9100]=np.float32(np.nan);right[9101]=np.inf;left[9102]=-np.inf;left[21000:21004]=np.array([0x7fc01234,0xffc04321,0x00000001,0x80000001],dtype=np.uint32).view(np.float32)
 elif name!='driven-transitions':raise ValueError(name)
 return np.ascontiguousarray(signals.stereo(left,right),dtype=np.float32)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'regression_reuse':'Existing root handover inputs. Actual initial/restore Output−6dB(normalized.5), intermediate nominal+1.2dB(.7). Earlier0dB label correction applies. No fresh holdout.', 'objective':'Exact complete stereo same-policy live1→8→1→4→2→8→1→4→8→1 with rate changes, suspend/resume,Color+Outputevents. Prefix28001 ends exactly at scheduled event boundary. Nonfinite results retained as raw words; finite fidelity scores undefined if nonfinite output.','rates':[8000,44100,48000,96000],'callbacks':[1,37,128,511],'profiles':['quiet-native','driven-transitions','stereo-divergence','nonfinite'],'policies':['off','sdkdefault'],'frames':32003,'prefix':28001,'controls':{'Fatness':67,'Color':78,'Gain':6,'Output':-6,'Mix':100,'AutoGain':0},'host_source_sha256':sha256(HERE/'handover_host.cpp'),'included_host_sha256':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),'recipe_sha256':sha256(Path(__file__)),'libraries':{name:{policy:sha256(path/('adaptive-'+policy+'.dylib'))for policy in ['off','sdkdefault']}for name,path in candidates.items()},'control_libraries':{policy:sha256(Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib')for policy in ['off','sdkdefault']},'limits':['bounded nativehost only; unchanged vendorobjects','suspend/resume is actual ABI behavior, no assumption of clearing all DSPstate','events split callback boundaries consistently for prefix check','no CPU/fidelity or deviceclaim']}
plan['input_sha256']={f'{rate}:{name}':hashlib.sha256(fixture(name,rate).tobytes()).hexdigest()for rate in plan['rates']for name in plan['profiles']};write_json(HERE/'noise-handover-plan.json',plan)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I'+str(get_include()),str(HERE/'handover_host.cpp'),'-o',str(STAGE/'host')]
p=subprocess.run(cmd,capture_output=True,text=True);result={'status':'running','build':{'argv':cmd,'exit':p.returncode,'stderr':p.stderr},'plan_sha256':sha256(HERE/'noise-handover-plan.json'),'cases':[]};write_json(HERE/'results/noise-handover.json',result);assert p.returncode==0,p.stderr

def render(plugin,x,rate,block):
 p=subprocess.run([str(STAGE/'host'),str(plugin),str(rate),str(block),str(len(x)),str(STAGE/'trace.json')],input=x.tobytes(),capture_output=True);assert p.returncode==0,p.stderr
 assert len(p.stdout)==x.nbytes
 return np.frombuffer(p.stdout,dtype=np.float32).reshape(-1,2),json.loads((STAGE/'trace.json').read_text())
try:
 for policy in plan['policies']:
  for rate in plan['rates']:
   for name in plan['profiles']:
    x=fixture(name,rate)
    for block in plan['callbacks']:
     control,trace=render(Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib',x,rate,block)
     for label,path in candidates.items():
      y,newtrace=render(path/('adaptive-'+policy+'.dylib'),x,rate,block);prefix,_=render(path/('adaptive-'+policy+'.dylib'),x[:plan['prefix']],rate,block)
      result['cases'].append({'candidate':label,'policy':policy,'rate':rate,'profile':name,'callback':block,'unequal_words':int(np.count_nonzero(y.view(np.uint32)!=control.view(np.uint32))),'first_mismatch_frame':next((int(i)for i in np.flatnonzero(np.any(y.view(np.uint32)!=control.view(np.uint32),axis=1))),None),'prefix_unequal_words':int(np.count_nonzero(prefix.view(np.uint32)!=y[:len(prefix)].view(np.uint32))),'nonfinite_output_words':int(np.count_nonzero(~np.isfinite(y))),'nonfinite_control_words':int(np.count_nonzero(~np.isfinite(control))),'hashes':{'control':hashlib.sha256(control.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest(),'prefix':hashlib.sha256(prefix.tobytes()).hexdigest()},'trace_matches':trace==newtrace,'events':newtrace})
    write_json(HERE/'results/noise-handover.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={label:{'cases':sum(c['candidate']==label for c in result['cases']),'word_exact':sum(c['candidate']==label and c['unequal_words']==0 for c in result['cases']),'prefix_exact':sum(c['candidate']==label and c['prefix_unequal_words']==0 for c in result['cases'])}for label in candidates};result['host_sha256']=sha256(STAGE/'host')
finally:write_json(HERE/'results/noise-handover.json',result)
print(result.get('summary'),flush=True)
