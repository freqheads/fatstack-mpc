from pathlib import Path
import ctypes,json,sys,numpy as np,difflib
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r3-043');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');up=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS')
s=ctypes.CDLL(str(O/'compose.dylib'));s.compose.argtypes=[fp,ctypes.c_int,ctypes.c_int,fp,fp,up];r=ctypes.CDLL('/private/tmp/fatstack-r3-017/stages.dylib');r.stages.argtypes=[fp,ctypes.c_int,ctypes.c_int,fp,fp,fp,fp,fp]
rows=[];fail=[];generated_hashes={};reset_failures=[];paths=[A/'compose.cpp',A/'runtime_bounded_sparse_composition.hpp',Path(__file__),O/'compose.dylib',Path('/private/tmp/fatstack-r3-017/stages.dylib')]
cases={}
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 p=Path('/private/tmp/fatstack-r2-085')/(name+'-capture.npy');paths.append(p);cap=np.load(p);cases[name]=(cap[:,:2],cap[:,2])
for name in ['hostile_hf','max','max_to_quiet','old002_22500']:
 p=Path('/private/tmp/fatstack-r3-036')/('input-8-'+name+'.f32');paths.append(p);x=np.fromfile(p,'f4');cases[name]=(np.stack([x,x],axis=1),np.full(len(x),.7 if name=='old002_22500'else .95,'f4'))
n=4096;t=np.arange(n);x=(1.4*np.sin(t*.27)).astype('f4');k=np.where((t//17)%2,.9,1.).astype('f4');cases['Color_steps']=(np.stack([x,-x],axis=1),k)
x=np.zeros(n,'f4');x[63]=64;x[129]=np.finfo('f4').max;x[257:260]=16;x[390:]=.8*np.sin(t[390:]*.19);cases['support_release']=(np.stack([x,-x],axis=1),k)
for name,(xx,kk)in cases.items():
 with audio_workspace() as workspace:
  q=workspace/'input.f32';np.ascontiguousarray(xx,'f4').tofile(q);generated_hashes[name+'/input']=sha256(q);np.ascontiguousarray(kk,'f4').tofile(q);generated_hashes[name+'/knees']=sha256(q)
 n=len(xx);xx=np.concatenate([xx,xx]);kk=np.ascontiguousarray(np.tile(kk,2),'f4');nn=len(xx)
 for f in [2,4,8]:
  for ch in range(2):
   x=np.ascontiguousarray(xx[:,ch],'f4');y=np.empty(nn,'f4');cnt=np.zeros(9,'u8');s.compose(x,nn,f,kk,y,cnt);reset_y=np.empty_like(y);reset_cnt=np.zeros_like(cnt);s.compose(x,nn,f,kk,reset_y,reset_cnt)
   if not(np.array_equal(y.view('u4'),reset_y.view('u4')) and np.array_equal(cnt,reset_cnt)):reset_failures.append({'case':name,'factor':f,'channel':ch})
   with audio_workspace() as workspace:
    q=workspace/'output.f32';y.tofile(q);generated_hashes[name+'/'+str(f)+'/'+str(ch)]=sha256(q)
   arr=[np.empty(nn*f,'f4')for _ in range(3)];ref=np.empty(nn,'f4');r.stages(x,nn,f,kk,*arr,ref)
   for rep,label in enumerate(['cold','warm_repeated_capture']):
    sl=slice(rep*n,(rep+1)*n);a=y[sl];b=ref[sl];finite=np.isfinite(a)&np.isfinite(b);delta=a[finite].astype(float)-b[finite];row={'case':name,'factor':f,'channel':ch,'state':label,'frames':n,'max_abs':float(abs(delta).max(initial=0)),'rms':float(np.sqrt(np.mean(delta*delta)))if len(delta)else None,'unequal_words':int(np.count_nonzero(a.view('u4')!=b.view('u4'))),'nonfinite_candidate':int(np.count_nonzero(~np.isfinite(a))),'nonfinite_reference':int(np.count_nonzero(~np.isfinite(b))),'complete_two_repetitions_counts':dict(zip(['all_up_macs','base_g_macs','event_macs','fallback_D_macs','fallback_frames','events','fallback_admitted_events','omitted_highrate_samples','drain_frames'],map(int,cnt))),'all_clip_samples_two_repetitions':nn*f,'direct_total_fir_macs_two_repetitions':nn*2*(32*f+1)};rows.append(row)
    if row['unequal_words']:fail.append({'case':name,'factor':f,'channel':ch,'state':label,'gate':'exact_words','unequal':row['unequal_words'],'max_abs':row['max_abs']})
H=O/'dsp-lab/src/dsp_lab/include/dsp_lab';paths+=list(H.glob('*.hpp'));paths += [Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h')]
for p in Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab').glob('runtime_*fir*f32.hpp'):paths.append(p)
limitations=['Limiter-stage wrapper only, not full plugin. No upstream compressor/output/legacy/default-build proof.','Actual CMSIS U and 2x D, Hermite clip, g65 and true sparse D at4/8. Same factors only.','U admission uses ceil(U taps/factor) base samples. Base eligibility uses65. Any omitted event starts ceil(D taps/factor) base drain; safe finite residuals continue admission during fallback. Conservative33 frame drain.','All admitted events including fallback are counted; full U and high-rate clipping retained. Counters exclude scans/shifts/queue indexing/copies/setup; no CPU claim.','Repeated capture warm state is limiter-only; calls reset/reconfigure; no live handover/factor transition test. MAX nonfinite behavior has no trap/exception contract.','No independent fidelity-over1x reference, hardware, listening, speed or promotion claim.']
write_json(A/'result.json',{'worker_id':'043','question':'Repair042 missing residual history using explicit U admission plus D drain','kind':'bounded_actual_limiter_stage_repair','status':'exact_gate_failed','method':'Complete042 stereo witness cohort plus Color step and support-release probes, cold/repeated warm; no fitting/trimming. Compile O2 ffp-contract=off fno-fast-math ARM_MATH_NEON.','commands':['python /private/tmp/fatstack-r3-043/setup.py',(O/'build-command.txt').read_text(),sys.executable+' '+str(Path(__file__))],'hashes':{str(p):sha256(p)for p in paths},'generated_array_hashes':generated_hashes,'reset_reconfigure_failures':reset_failures,'scalar_metrics':rows,'full_failures':fail,'conclusion':'All80 4x/8x records fail exact words, with maximum finite error4.112720489501953e-06 versus042 maximum5.09747. All40 2x records pass exact words. Explicit admission/drain removes the observed large release error but does not establish universal equivalence. No promotion.','limitations':limitations,'artifacts':{'runnable':str(Path(__file__)),'library':str(O/'compose.dylib'),'private_shared_tree':str(O/'dsp-lab')}})
print(json.dumps({'rows':len(rows),'exact_failures':len(fail),'max_finite_error':max(r['max_abs']for r in rows),'2x_failures':sum(a['factor']==2 for a in fail)}))
