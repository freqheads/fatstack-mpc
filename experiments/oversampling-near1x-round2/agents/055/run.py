from pathlib import Path
import ctypes,json,sys,subprocess,hashlib
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab import signals
from dsp_lab.metrics import band_energy_db
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-055');P.mkdir(exist_ok=True)
plan={'input_safe':'whole-record summed STFT HF/total energy above .2Fs < .001; every time window retained','residual_safe':'maximum STFT nonlinear residual energy above base Nyquist < -70dB at 8x','target':'Complete unfitted delayed base clipper vs 8x current FIR screens; filter mismatch included, NOT alias-only','thresholds':'Exploratory engineering indicators; no hearing threshold and no certified detector','rate':48000,'nperseg_input':1024,'nperseg_high':8192,'overlap_fraction':.5,'power_floor':1e-30,'new_cases':['hot997','hot3901','hot6001','quiet22001','biased3901','impulse']}
write_json(A/'PLAN.json',plan)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include()),'-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dll.render.argtypes=[fp,fp,fp,fp,ctypes.c_int,ctypes.c_int];dll.base.argtypes=[fp,fp,fp,ctypes.c_int]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
# Existing shared metric API computes every STFT bin/channel/window; no new generic implementation.
def indicators(x,res):
 z=band_energy_db(x,48000,[0,9600,24001],nperseg=1024,noverlap=512,power_floor=1e-30);e=10**(z/10);ratio=float(e[1].sum()/max(e.sum(),1e-30))
 b=band_energy_db(res,384000,[0,24000,192001],nperseg=8192,noverlap=4096,power_floor=1e-30);return ratio,float(b[1].max())
def evaluate(name,x,k,source):
 x=np.ascontiguousarray(x,np.float32);k=np.ascontiguousarray(k,np.float32);ys=[];rs=[];bs=[]
 for c in range(2):
  v=np.ascontiguousarray(x[:,c]);y=np.empty(len(x),np.float32);res=np.empty(len(x)*8,np.float32);b=np.empty_like(y);dll.render(v,k,y,res,len(x),8);dll.base(v,k,b,len(x));ys.append(y);rs.append(res);bs.append(b)
 y=np.column_stack(ys);res=np.column_stack(rs);base=np.pad(np.column_stack(bs),((32,0),(0,0)))[:len(x)]
 m=study.score(y,base,48000);h,r=indicators(x,res);row={'name':name,'source':source,'frames':len(x),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'knee_sha256':hashlib.sha256(k.tobytes()).hexdigest(),'input_hf_ratio':h,'residual_above_nyquist_db':r,'input_safe':h<.001,'residual_safe':r< -70,'unsafe_screen':not m['screen_pass'],'metrics':m,'rendered_high_samples':len(x)*8*2,'native_stage':'8x upsample+production softClip residual+decimator; then offlineSTFT'}
 np.savez(P/(name+'.npz'),x=x,k=k,y8=y,base32=base,residual8=res);row['raw_path']=str(P/(name+'.npz'));row['raw_sha256']=sha256(P/(name+'.npz'));return row
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated']:
 p=Path('/private/tmp/fatstack-r2-085')/(name+'-capture.npy');v=np.load(p);rows.append(evaluate(name,v[:,:2],v[:,2],'actual085commoncorelimitercapture:'+sha256(p)))
t=signals.time_axis(48000,16384)
for name,f,a,bias in [('hot997',997,3,0),('hot3901',3901,3,0),('hot6001',6001,3,0),('quiet22001',22001,.01,0),('biased3901',3901,.5,1),('impulse',0,0,0)]:
 v=signals.tone(t,f,a)+bias;v[:1024]=0;v[-2048:]=0
 if name=='impulse':v[2048]=3
 rows.append(evaluate(name,signals.stereo(v,-.37*v),np.full(len(t),.7,np.float32),'fresh synthetic nonmusical diagnostic'))
summary={'cases':len(rows),'input_false_safe':sum(r['input_safe'] and r['unsafe_screen'] for r in rows),'residual_false_safe':sum(r['residual_safe'] and r['unsafe_screen'] for r in rows),'input_safe':sum(r['input_safe'] for r in rows),'residual_safe':sum(r['residual_safe'] for r in rows)}
result={'worker_id':'055','question':'Actual nonlinear residual band indicator versus input-only HF','kind':'experiment','status':'measured_counterexamples_and_cost_adapter','method':'NativeAppleARM64 strictFloat shared DSP Lab FirF32/PolyphaseFirF32 + production softClip and exact Fatstack coefficient/control recipe; five actual085 limiter streams plus six fresh diagnostics. Existing DSP Lab band_energy_db supplies offline STFT, signals/provenance/score reused. No new generic API or duplicate needed. Complete records retain startup/events/tails; fixed analytical32 delay only.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'probe_source':sha256(A/'probe.cpp'),'recipe':sha256(A/'run.py'),'binary':sha256(P/'probe.dylib'),'PLAN':sha256(A/'PLAN.json'),'shared_fir':sha256(Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'))},'scalar_results':summary,'retained_negative_control':'floor-negative-control.json retains first invalid maxperwindow ratio: silent windows at explicit equal band floors produce ratio0.5 and make every input unsafe. Whole-record energy aggregation is declared before rerender and matches prior global-energy question.','cases':rows,'conclusion':'Actual residual HF can expose harmonics absent from input, but neither indicator certifies waveform preservation. Residual analysis already performs high-rate nonlinear work; no cheap controller or CPU saving demonstrated.','limits':['Isolated clipper-domain native test, not integrated SDK controller or MPC.','STFT windows use lookahead/offline context; not causal streaming detector. Native render adapter includes upsampling, curve, residual and decimator; FFT analysis and history/control/transition costs must be included in any future totalcallback timing.','Thresholds frozen before render but exploratory; no universal bound, hearing threshold or approved CPU cutoff.','1x-vs8x mismatch includes filters/phase/rounding as well as alias; residual band power is not a quality score. Upstream compressor alias remains in captured streams.','No CPU clocks/hardware/listening. Reusable infrastructure reused without modifying shared checkout.'],'candidate_path':str(P/'probe.dylib')}
write_json(A/'result.json',result);print(json.dumps(summary));print([(r['name'],round(r['input_hf_ratio'],6),round(r['residual_above_nyquist_db'],2),r['input_safe'],r['residual_safe'],r['unsafe_screen']) for r in rows])
