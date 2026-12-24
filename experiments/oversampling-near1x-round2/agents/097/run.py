from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib,datetime,ctypes
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-097');P.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as s
LIBS={'candidate':Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib'),'std':Path('/private/tmp/fatstack-r2-composed/cmsis-std/auto.dylib'),'fixed':Path('/private/tmp/fatstack-stable-island-final/island.dylib')}
if sys.argv[-1]=='--freeze':
 n=62077;rate=48000;t=signals.time_axis(rate,n);gate=((t>.0317)&(t<1.0173)).astype(float);x={}
 l=signals.log_sweep(t,137,22379,.81)*gate;r=(signals.tone(t,1237.19,.49)+signals.tone(t,18133.71,.39))*gate
 x['crossed_sweep_pair']=signals.stereo(l,r).astype('f4')
 l=signals.normal_noise(.23,n,seed=97020261224)*gate;r=signals.normal_noise(.19,n,seed=97020261225)*gate
 for k,v in [(1531,4.7),(19417,-6.3),(36001,3.1),(47879,-2.9)]:l[k]+=v;r[k+17]-=.81*v
 x['independent_burst_offsets']=signals.stereo(l,r).astype('f4')
 l=(signals.tone(t,15379.37,.91)+signals.tone(t,191.83,.43))*gate;r=(-signals.tone(t,15379.37,.67)+signals.tone(t,17837.53,.41))*gate
 l[(t>.4873)&(t<.5131)]*=-1;r[(t>.8113)&(t<.8397)]*=-1
 x['inharmonic_phase_reversals']=signals.stereo(l,r).astype('f4')
 l=np.zeros(n);r=np.zeros(n)
 for start,end,level in [(2137,9911,.000071),(17431,29117,.86),(36593,48713,1.63)]:
  l[start:end]=level*(1+.19*signals.tone(t[start:end],2713.37,1));r[start+23:end+23]=-level*(.71+.17*signals.tone(t[start:end],9319.71,1))
 x['biased_plateau_stereo_wake']=signals.stereo(l,r).astype('f4')
 np.savez(P/'inputs.npz',**x)
 controls=[[17,83,-7],[82,11,18],[93,72,6],[43,97,24]]
 plan={'worker_id':'097','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Prospectively frozen after interim candidate ranking; inputs were not used to select CMSISLUT. Synthetic nonmusical numerical diagnostics, no representative listening material.','rate':rate,'frames':n,'names':list(x),'controls':dict(zip(x,controls)),'block':113,'policies':['2x','4x','8x'],'events':True,'event_semantics':'Existing host: at .75seconds sets Fatness90 Color95 Gain12; exact source hashed','parameters':'Mix100 AutoGainOff Output0 default; fresh instance eachrender','complete_record':'startup/allattacks/events/tails kept; no fitting/delay/gain/normalization','gates':{'rms_dbfs':-70,'peak_dbfs':-45,'worst10ms_dbfs':-55,'snr_db':60},'input_hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in x.items()},'input_archive_sha256':sha256(P/'inputs.npz'),'recipe_sha256':sha256(A/'run.py'),'library_hashes':{k:sha256(v) for k,v in LIBS.items()},'host_source_sha256':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),'host_binary_sha256':sha256(Path('/private/tmp/fatstack-stable-island-final/host'))}
 write_json(A/'PLAN.json',plan);print('FROZEN',sha256(A/'PLAN.json'));sys.exit()
plan=json.loads((A/'PLAN.json').read_text());assert sha256(A/'run.py')==plan['recipe_sha256'];assert sha256(P/'inputs.npz')==plan['input_archive_sha256'];inputs=np.load(P/'inputs.npz');rows=[];raw={}
for name in plan['names']:
 x=inputs[name];assert hashlib.sha256(x.tobytes()).hexdigest()==plan['input_hashes'][name]
 for policy in plan['policies']:
  ys={};traces={}
  for k,lib in LIBS.items():
   assert sha256(lib)==plan['library_hashes'][k]
   ys[k],traces[k]=s.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,plan['rate'],plan['block'],plan['controls'][name],policy,True)
   raw[name+'_'+policy+'_'+k]=ys[k]
  rows.append({'name':name,'policy':policy,'frames':len(x),'controls':plan['controls'][name],'candidate_vs_integrated_std':s.score(ys['std'],ys['candidate'],48000),'candidate_vs_fixed_original_double':s.score(ys['fixed'],ys['candidate'],48000),'trace':traces['candidate']})
np.savez(P/'outputs.npz',**raw)
# Separate clipper-reference applicability diagnostic on one NEW static-control input.
# Observer agrees with host only for static controls; do not mix host .75s automation with observer events.
name='inharmonic_phase_reversals';x=inputs[name];controls=plan['controls'][name]
dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
cap=ctypes.CDLL('/private/tmp/fatstack-r2-085/capture.dylib');cap.capture.argtypes=[fp,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,dp,ctypes.c_int]
capture=np.empty((len(x),8),np.float64);cap.capture(x,len(x),*controls,capture,0)
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
k=np.ascontiguousarray(capture[:,2],dtype=np.float32);outs={}
for factor in [64,128]:
 ch=[]
 for c in range(2):
  inp=np.ascontiguousarray(capture[:,c]);out=np.empty_like(inp);ref.reference(inp,k,out,len(inp),factor,128,.49);ch.append(out)
 outs[factor]=np.column_stack(ch).astype('f4')
refrow={'name':name,'controls':controls,'host_automation':False,'scope':'Separate fresh-input commoncore-limiter reference convergence, NOT full SDK quality. No fitted alignment; long64/128 share128-frame latency. Upstream alias remains.','long64_vs128':s.score(outs[128],outs[64],48000),'capture_hash':hashlib.sha256(capture.tobytes()).hexdigest(),'knee_range':[float(k.min()),float(k.max())]}
np.savez(P/'reference-records.npz',capture=capture,long64=outs[64],long128=outs[128])
result={'worker_id':'097','question':'Prospective new input/control holdout for integrated CMSISLUT','kind':'experiment','status':'measured','method':'NativeAppleARM64 completeSDKwrapper prospective frozen4newstereoinputs×3ceilings,48k/113callbacks, freshinstances andexisting .75s automation. DSP Lab signals/hosttransport/metrics/provenance via existingFatstackadapter. No newgenericAPI. Separate actualcommoncoreobserver capture feeds003long64/128constant-knee-compatible reference with dynamicallysmoothedmetadata.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')+' --freeze','/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')+' --render'],'scalar_results':{'complete_records':len(rows),'std_same_ceiling_screen_passes':sum(r['candidate_vs_integrated_std']['screen_pass'] for r in rows),'original_fixed_ceiling_screen_passes':sum(r['candidate_vs_fixed_original_double']['screen_pass'] for r in rows),'original_fixed_ceiling_failures':sum(not r['candidate_vs_fixed_original_double']['screen_pass'] for r in rows),'independent_reference_convergence_pass':refrow['long64_vs128']['screen_pass']},'cases':rows,'reference_diagnostic':refrow,'hashes':{'plan':sha256(A/'PLAN.json'),'recipe':sha256(A/'run.py'),'inputs':sha256(P/'inputs.npz'),'outputs':sha256(P/'outputs.npz'),'reference_records':sha256(P/'reference-records.npz'),'reference_binary':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'observer_binary':sha256(Path('/private/tmp/fatstack-r2-085/capture.dylib')),**plan['library_hashes']},'conclusion':'Retain every complete-record score; frozen after candidate choice but before these outputs. This is prospective screening, not listening, wholeplugin ideal reference, or CPU evidence.','limits':['NoCPUtimings/MPC/listening/generalizationclaim. Fourrecipes×3ceilings are12records not12independentprogrammaterials.','Only48k/block113 tested; noceilingautomation/chunk/ratevalidation here.','Originalfixedreference has sharedfinitefilter/upstreamaliasbias; independent003diagnostic isclipperlevel, staticexternalcontrols, notcompletetimevaryingSDKoracle.','No authorizedrepresentativeprogrammaterial orhearingthreshold. Candidatewasalreadychosenusingearliercohort, thisholdout wasfrozenafterthatselection.','Savedrawoutputsremainlocal, scalarreports/hashesonlyinrepo.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
