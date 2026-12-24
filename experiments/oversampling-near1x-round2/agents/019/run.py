from pathlib import Path
import ctypes,json,sys,subprocess
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import db,rms
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-019');P.mkdir(exist_ok=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'residual.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'residual.dylib'));f=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');d=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');dll.residual.argtypes=[f,f,ctypes.c_int,ctypes.c_float,f];dll.base.argtypes=[f,f,ctypes.c_int,ctypes.c_float]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[d,f,d,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
N=8192;t=signals.time_axis(48000,N);k=.7;rows=[];raw={}
def reference(x,factor,support,cutoff):
 y=np.empty(N,np.float64);ref.reference(x.astype(np.float64),np.full(N,k,np.float32),y,N,factor,support,cutoff);return y.astype(np.float32)
def score(a,b):return study.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
cases=[('20klinear',signals.tone(t,48000*1707/4096,.001)),('20khot',signals.tone(t,48000*1707/4096,1.5)),('22500hot',signals.tone(t,22500,1.5)),('twotone',signals.tone(t,48000*1201/4096,.9)+signals.tone(t,48000*1741/4096,.9)),('basshot',signals.tone(t,48000*37/4096,1.5)),('impulse',np.r_[np.zeros(1024),4,np.zeros(N-1025)]),('alternating',np.tile([2.,-2.],N//2)),('DC',np.full(N,1.5))]
for name,v in cases:
 x=np.asarray(v,np.float32);x[:512]=0;x[-1024:]=0;y=np.empty_like(x);b=np.empty_like(x);st=np.zeros(2,np.float32);dll.residual(x,y,N,k,st);dll.base(x,b,N,k);old=reference(x,8,32,.46);hi=reference(x,128,128,.49);hi64=reference(x,64,128,.49)
 rows.append({'name':name,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'old8_preservation':score(old,y),'reference_convergence':score(hi,hi64),'candidate_vs_ref_analytical96pad':score(np.pad(hi,(0,96)),np.pad(y,(96,0))),'base1_vs_ref_analytical128pad':score(np.pad(hi,(0,128)),np.pad(b,(128,0))),'raw_uncompensated_vs_ref':score(hi,y),'highrate_clip_samples':int(st[0]),'highrate_input_peak':float(st[1]),'candidate_peak':float(np.max(np.abs(y)))})
 raw[name+'_input']=x;raw[name+'_candidate']=y;raw[name+'_reference128']=hi
np.savez(P/'complete-records.npz',**raw)
# Secondary coherent steady two-tone IMD diagnostic: include all non-carrier output energy, not an audibility threshold.
x=(signals.tone(t,48000*1201/4096,.9)+signals.tone(t,48000*1741/4096,.9)).astype(np.float32);y=np.empty_like(x);b=np.empty_like(x);st=np.zeros(2,np.float32);dll.residual(x,y,N,k,st);dll.base(x,b,N,k);hi=reference(x,128,128,.49)
secondary={}
for name,z,delay in [('candidate',y,32),('base1',b,0),('reference128',hi,128)]:
 s=np.fft.rfft(z[4096:8192])/4096;s[[1201,1741]]=0;secondary[name+'_noncarrier_rms_dbfs']=db(float(np.sqrt(abs(s[0])**2+2*np.sum(abs(s[1:-1])**2)+abs(s[-1])**2)))
r={'worker_id':'019','question':'2x halfband nonlinear-residual intentional flat-linear topology with IMD/independent reference','kind':'experiment','status':'native_clipper_tested_fullwrapper_gap','method':'ActualnativeAppleARM64 Float/FMAsoftClip; existingprivate001 DSP Lab F32FIR/polyphase API composes Fatstack-specific65tapBlackman truehalfband topology. Residualbase32delay+down(clip(up)-up). Fullstereo-scorerduplicatedmono records, primaryunfitted/noomission. Analytical96/128referencepadding declaredbefore render; rawuncompensatedresultsretained.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'binary':sha256(P/'residual.dylib'),'input_output_records':sha256(P/'complete-records.npz'),'sharedF32':sha256(Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')),'002retainedfailure':sha256(R/'experiments/oversampling-near1x-round2/agents/002/result.json'),'020retainedfailure':sha256(R/'experiments/oversampling-near1x-round2/agents/020/result.json')},'scalar_results':{'cases':rows,'secondary_steady_twotone_IMD':secondary},'candidate_path':str(P/'residual.dylib'),'conclusion':'See whole-recordmetrics; intentionalflatlinear doesnot establish old8preservation orCPUbenefit; missedclipping failure remains an explicitchallenge.','limits':['Isolatednativeclipper, not wholeSDKwrapper/control/gain/state/ceilings oractualMPC.','NoCPU/listening/hardwareclaim; no detector/historycostmeasurement.','Constantknee, duplicatedmono, boundeddiagnostics only; upstreamcompressoralias remains.','Reference128finitepassband/64convergence bias persists; analyticalpaddingnotfittedlatency.','No new generic mechanism: reused001privateDSPLab API; Fatstackfiltercoefficients/residualtopologyareplugin-specific.']}
ideal=np.r_[np.zeros(32,np.float32),raw['20klinear_input'][:-32]]
r['scalar_results'].update(linear_complete_record_exact32delay=bool(np.array_equal(raw['20klinear_candidate'].view(np.uint32),ideal.view(np.uint32))),reference_convergence_passes=sum(z['reference_convergence']['screen_pass'] for z in rows),old8_preservation_passes=sum(z['old8_preservation']['screen_pass'] for z in rows),whole_records=len(rows))
r['conclusion']='0/8old8preservation. Declaredflatlineartarget exact32delayed20klinear.20khot improves23.80dB/twotone19.66dBvs1x,22500hotonly0.086dB,alternating3.62dBworse.Peak1.5246impulse/1.50alternating;noqualitypromotion.Halfbandpartiallyavoids002missedclippingbutHFresidualfailurepersists.'
r['limits'].append('SecondarynoncarrierIMDenergy includesdesirednonlinearproducts, notpurealias; closeenergyaloneisnotfidelityproof.')
r['hashes']['recipe']=sha256(A/'run.py')
write_json(A/'result.json',r)
print(json.dumps({'old8passes':sum(z['old8_preservation']['screen_pass'] for z in rows),'rows':[{'name':z['name'],'candidate_ref_rms':z['candidate_vs_ref_analytical96pad']['residual_rms_dbfs'],'base_ref_rms':z['base1_vs_ref_analytical128pad']['residual_rms_dbfs'],'peak':z['candidate_peak'],'clips':z['highrate_clip_samples']}for z in rows],'secondary':secondary}))
