from pathlib import Path
import sys,json,hashlib
from types import SimpleNamespace
import numpy as np
from scipy.signal import resample_poly,firwin,freqz
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r3-005')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
lib=Path('/private/tmp/fatstack-stable-island-final/auto.dylib')
args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib)
controls=[90,70,6];rate=48000;n=8192;t=signals.time_axis(rate,n)
z=signals.tone(t,997,.5)+signals.tone(t,10501,.24)
z*=np.where((t>.025)&(t<.11),1.,0.);z[2048:2052]+=.7
x=signals.stereo(z,-.61*z).astype(np.float32)
raw={'input':x}; aligned={}; rows=[];responses=[];commands=[]
def render(a,sr,block):
 commands.append(study.command(args,'render',sr,block,controls,'1x',False,len(a)))
 return study.render(args,a,sr,block,controls,'1x')[0]
for f in [4,8,16,32]:
 taps=firwin(128*f+1,.98/f,window='blackman')
 hi=resample_poly(x,f,1,axis=0,window=taps).astype(np.float32)
 y=render(hi,rate*f,128*f)
 raw['high_'+str(f)]=y
 unshifted=resample_poly(y,1,f,axis=0,window=taps).astype(np.float32);raw['raw_'+str(f)]=unshifted
 padded=np.pad(y,((32*f-32,32),(0,0)))
 aligned[f]=resample_poly(padded,1,f,axis=0,window=taps).astype(np.float32);raw['analytical_'+str(f)]=aligned[f]
 w,h=freqz(taps,worN=65536,fs=rate*f)
 passmag=np.abs(h[w<=20000]);stopmag=np.abs(h[w>=26000])
 responses.append({'factor':f,'tap_sha256':hashlib.sha256(taps.tobytes()).hexdigest(),'passband_0_20k_min_db':float(20*np.log10(passmag.min())),'passband_0_20k_max_db':float(20*np.log10(passmag.max())),'stopband_above26k_max_db':float(20*np.log10(stopmag.max())),'declared_group_delay_base':64,'requested_rate':rate*f,'source_clamped_rate':min(rate*f,384000)})
 if f>4:rows.append({'from_factor':f//2,'to_factor':f,'raw':study.score(raw['raw_'+str(f)],raw['raw_'+str(f//2)],rate),'analytical32base':study.score(aligned[f],aligned[f//2],rate)})
 if f==8:
  neg=render(hi,rate*f,128);raw['negative_callback128_high']=neg
  negative=study.score(y,neg,rate*f)
# Same discrete sequence at two nominal rates: equality would expose clock clamp.
clock_input=np.repeat(x[:2048],4,axis=0)
c16=render(clock_input,768000,128);c32=render(clock_input,1536000,128)
raw['clock_input']=clock_input;raw['clock768k']=c16;raw['clock1536k']=c32
clock=study.score(c16,c32,768000)
with audio_workspace() as work:
 temporary=work/'records.npz';np.savez(temporary,**raw)
 import shutil
 path=P/'records.npz';shutil.copyfile(temporary,path)
hashes={'script':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'library':sha256(lib),'host':sha256(args.output/'host'),'build_manifest':sha256(args.output/'build.json'),'input':hashlib.sha256(x.tobytes()).hexdigest(),'records':sha256(path),'core_source':sha256(ROOT/'plugins/Fatstack/src/Fatstack.cpp'),'shared_include_smoothing':sha256(Path('/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/runtime_smoothing.hpp'))}
build=json.loads((args.output/'build.json').read_text())
assert hashes['core_source']==build['source_files']['plugins/Fatstack/src/Fatstack.cpp']
r={'run_command':'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py'),'binary_source_hashes':build['source_files'],'binary_build_flags':build['flags'],'core_source_matches_build_manifest':True,'worker_id':'005','question':'Can whole-wrapper elevated-rate rendering serve as an upstream-inclusive independent alias reference?','kind':'actual_reference_recipe_falsification','status':'completed_recipe_rejected','method':json.loads((A/'PLAN.json').read_text()),'commands':commands,'hashes':hashes,'shared_dependency':toolchain(),'scalar_metrics':{'convergence_cases':len(rows),'convergence_passes':sum(z['analytical32base']['screen_pass'] for z in rows),'clock_identical_words':clock['float_words']-clock['unequal_float_words'],'clock_total_words':clock['float_words'],'negative_cadence_unequal_words':negative['unequal_float_words'],'negative_cadence_residual_rms_dbfs':negative['residual_rms_dbfs']},'convergence':rows,'negative_cadence':negative,'same_sequence_requested_rate_clock_control':clock,'resampler_response':responses,'full_failures':[z for z in rows if not z['analytical32base']['screen_pass']],'conclusion':'Reject elevated-rate unchanged-core oracle: core clamps rate above384k. Increasing nominal factor beyond8 changes physical time constants instead of converging to the intended chain. Identical discrete-output clock control and actual full-chain convergence retained. This is upstream-inclusive falsification, not a qualified replacement oracle.','limitations':['No production edits, new shared mechanism, CPU timing, device, listening or speed claim.','Actual compiled full wrapper is used, but it shares production math and therefore cannot independently validate production nonlinear formulas.','Fixed64 internal chunks, rate-dependent idle gates, coefficient updates and control smoothing remain core policies; preserving host callback duration cannot establish physical equivalence.','Declared32high wrapper delay and offline FIR centering are prospective models; raw records retained. No delay measured/fitted.','Held controls with signal startup/step/silence/tail; no parameter automation, AG, Mix or reset cohort.','Resampler response is baseline measurement, not an approved passband/alias acceptance specification.','Negative callback cadence may be numerically insensitive for this held-control cohort; report actual count without manufacturing success.'],'artifact_paths':[str(path),str(A/'run.py'),str(A/'PLAN.json')]}
write_json(A/'result.json',r);print(json.dumps(r['scalar_metrics']));print(path)
