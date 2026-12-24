from pathlib import Path
import sys,json,subprocess,ctypes,shutil,hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent; R=A.parents[3];O=Path('/private/tmp/fatstack-r3-068');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
src=Path('/private/tmp/fatstack-r3-balanced/src');shutil.copytree(src,O/'src',dirs_exist_ok=True)
p=O/'src/FatstackCore.h';s=p.read_text();key='limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? std::copysign(1.0,a[ch][n]) :';assert key in s;s=s.replace(key,'');p.write_text(s)
cpp=r'''
#define FATSTACK_LIMITER_ISLAND 1
#include "FatstackCore.h"
struct Capture{double* rows;int position=0;};
void observe(void*o,const double*l,const double*r,const float*k,const float*yl,const float*yr,const double*g,bool active,bool post,int n){auto&s=*static_cast<Capture*>(o);for(int j=0;j<n;++j){double*p=s.rows+8*s.position++;p[0]=l[j];p[1]=r[j];p[2]=k[j];p[3]=g[j];p[4]=yl[j];p[5]=yr[j];p[6]=active;p[7]=post;}}
extern "C" void capture(const float*x,int N,double*rows,float*y,int on){FatstackCore c;c.set(0,-12);c.set(1,55);c.set(2,40);c.setNormalised(3,.5);c.prepare(48000,37);Capture z{rows};if(on)c.setLimiterObserver(observe,&z);float a[2][37],b[2][37];const float*in[]={a[0],a[1]};float*out[]={b[0],b[1]};for(int pos=0;pos<N;){int q=pos<1024?0:pos<3072?1:pos<5120?2:3;c.set(0,(float[]){-12,6,-18,0}[q]);c.set(1,(float[]){55,95,15,55}[q]);c.set(2,(float[]){40,95,5,40}[q]);int n=std::min(37,N-pos);for(int ev:{1024,3072,5120})if(ev>pos)n=std::min(n,ev-pos);for(int j=0;j<n;++j)for(int ch=0;ch<2;++ch)a[ch][j]=x[2*(pos+j)+ch];mpc::ProcessContext ctx;ctx.inputs=in;ctx.outputs=out;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=n;c.process(ctx);for(int j=0;j<n;++j)for(int ch=0;ch<2;++ch)y[2*(pos+j)+ch]=b[ch][j];pos+=n;}}
extern "C" void reconstruct(const double*p,float*y,int N){for(int n=0;n<N;++n)for(int ch=0;ch<2;++ch){float v=p[8*n+6]?fatstackDynamics::softClip(float(p[8*n+ch]),float(p[8*n+2])):float(p[8*n+ch]);if(p[8*n+7])v=fatstackDynamics::multiply(v,fatstackMath::decibels(-.1f));y[2*n+ch]=float(v*p[8*n+3]);}}
extern "C" float postgain(){return fatstackMath::decibels(-.1f);}
'''
(O/'capture.cpp').write_text(cpp)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(O/'src'),'-I/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-shared','-dynamiclib',str(O/'capture.cpp'),'-o',str(O/'capture.dylib')];subprocess.run(cmd,check=True,capture_output=True)
dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib=ctypes.CDLL(str(O/'capture.dylib'));lib.capture.argtypes=[fp,ctypes.c_int,dp,fp,ctypes.c_int];lib.reconstruct.argtypes=[dp,fp,ctypes.c_int];lib.postgain.restype=ctypes.c_float
refpath=Path('/private/tmp/fatstack-r2-003/reference.dylib');ref=ctypes.CDLL(str(refpath));ref.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
def score(a,b):return study.score(np.ascontiguousarray(a,np.float32),np.ascontiguousarray(b,np.float32),48000)
def delay(a,n):return np.pad(a,((n,0),)+((0,0),)*(a.ndim-1))[:len(a)]
def reference(cap,f,kshift=0):
 ys=[];k=np.ascontiguousarray(np.roll(cap[:,2],kshift),np.float32)
 for ch in range(2):
  x=np.ascontiguousarray(cap[:,ch]);y=np.empty_like(x);ref.reference(x,k,y,len(x),f,128,.49);ys.append(y)
 return np.column_stack(ys).astype(np.float32)
n=8192;rng=np.random.default_rng(68068);x=rng.uniform(-1,1,(n,2)).astype('f4');x[:,0]*=1.4;x[:,1]*=.73;x[:257]=0;x[5800:]=0;x[3072:3080,1]=2
cap=np.empty((n,8),np.float64);y=np.empty_like(x);plain=np.empty_like(x);recon=np.empty_like(x)
lib.capture(x,n,cap,y,1);lib.capture(x,n,np.empty_like(cap),plain,0);lib.reconstruct(cap,recon,n)
h64=reference(cap,64);h128=reference(cap,128);kbad=reference(cap,64,17)
post=np.float32(lib.postgain());gain=delay(cap[:,3],128);project=lambda h,g:((h*post).astype(np.float32)*g[:,None]).astype(np.float32)
p64=project(h64,gain);p128=project(h128,gain);bad_gain=project(h128,cap[:,3]);bad_unity=project(h128,np.ones(n));bad_knee=project(kbad,gain)
# Core itself has no wrapper latency. Product representation inserts32; reference128.
product=np.pad(y,((32,0),(0,0)));raw=score(np.pad(p128,((0,32),(0,0))),product);aligned=score(np.pad(p128,((0,128),(0,0))),np.pad(product,((96,0),(0,0))))
# Retain independent exact observer records. No fitting, normalization or sample removal.
with audio_workspace() as media:
 artifact=media/'records.npz';np.savez(artifact,input=x,capture=cap,core=y,unobserved=plain,reconstruction=recon,reference64=p64,reference128=p128,undelayed_gain=bad_gain,unity_gain=bad_unity,knee_shift17=bad_knee);shutil.copy2(artifact,O/'records.npz')
# Actual prior030 full SDK per-sample observations include dynamic wrapperOutput/Mix/AG.
# This is conditional accounting ONLY. Do not infer reference-dependent AG equals observed AG.
prior=json.load(open(R/'experiments/oversampling-fidelity-round3/agents/030/result.json'));chosen=next(v for v in prior['cases'] if v['workload']=='busy_transients' and v['configuration']==2 and v['block']==37 and v['factor']==8);obs=np.load(chosen['artifact']);wt=obs['candidate_trace'];actual=obs['candidate'];wet=wt[:,:2];ag=wt[:,2,None];mix=wt[:,3,None];out=wt[:,4,None];dry=wt[:,6:8]
conditional=((dry*(1-mix)+wet*ag*mix)*out).astype('f4');omit_output=(dry*(1-mix)+wet*ag*mix).astype('f4');target=wt[:,5,None];target_mix=((dry*(1-target)+wet*ag*target)*out).astype('f4')
wrapper={'source_artifact':chosen['artifact'],'source_artifact_sha256':sha256(chosen['artifact']),'actual_source':'planned candidate from030; BALANCED/050 not independently observed in068','conditional_reconstruction':score(actual,conditional),'negative_no_Output':score(actual,omit_output),'negative_target_Mix':score(actual,target_mix),'wrapper_output_minmax':[float(out.min()),float(out.max())],'smoothed_mix_minmax':[float(mix.min()),float(mix.max())],'observed_AG_minmax':[float(ag.min()),float(ag.max())],'AG_reference_mismatch_warning':'030/061 show route-dependent estimator differences. Observed AG is conditional; no independent reference estimator or whole-chain oracle.'}
checks={'observer_unequal_words':int(np.count_nonzero(y.view('u4')!=plain.view('u4'))),'reconstruction_unequal_words':int(np.count_nonzero(y.view('u4')!=recon.view('u4'))),'all_finite':bool(all(np.isfinite(v).all() for v in [cap,y,h64,h128,p64,p128])),'gain_minmax':[float(cap[:,3].min()),float(cap[:,3].max())],'knee_minmax':[float(cap[:,2].min()),float(cap[:,2].max())],'active_samples':int(cap[:,6].sum()),'post_active_samples':int(cap[:,7].sum()),'reference64_128_convergence':score(p128,p64),'raw_product32_vs_reference128':raw,'analytical96_product_vs_reference128':aligned,'negative_undelayed_core_gain':score(p128,bad_gain),'negative_unity_core_gain':score(p128,bad_unity),'negative_shifted_knee17':score(p64,bad_knee)}
failures=[]
for k,v in checks.items():
 if isinstance(v,dict) and not v['screen_pass']:failures.append({'check':k,'metrics':v,'classification':'retained adverse score; negative controls intentionally differ' if k.startswith('negative') else 'engineering screen failure'})
for k,v in wrapper.items():
 if isinstance(v,dict) and 'screen_pass'in v and not v['screen_pass']:failures.append({'check':'wrapper_'+k,'metrics':v,'classification':'intentional premise-negative-control' if k.startswith('negative') else 'conditional reconstruction failure'})
if checks['negative_shifted_knee17']['screen_pass']:failures.append({'check':'negative_shifted_knee17_insufficient_sensitivity','metrics':checks['negative_shifted_knee17'],'classification':'premise-negative-control failed to fail original engineering screen'})
hashes={str(p):sha256(p) for p in [A/'run.py',A/'plan.json',O/'capture.cpp',O/'capture.dylib',O/'records.npz',O/'src/FatstackCore.h',src/'FatstackCore.h',refpath,R/'experiments/oversampling-near1x-round2/agents/003/reference.cpp']}
hashes['shared_dependencies']={str(p):sha256(p) for p in Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include').rglob('*.hpp')}
r={'worker_id':'068','question':'Dynamic full-record clipper reference postgain/metadata model with declared timing','kind':'actual_core_metadata_probe_and_conditional_SDK_projection','status':'completed_with_retained_reference_and_negative_control_failures','method':json.load(open(A/'plan.json')),'commands':[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],'hashes':hashes,'scalar_metrics':checks,'conditional_wrapper':wrapper,'full_failures':failures,'premise_negative_control_limit':{'knee_shift17_detected_by_original_screen':False,'interpretation':'Shifted knee changes words but passes original screen; this cohort does not qualify arbitrary knee phase or metadata interpolation.'},'conclusion':'Dynamic core Output is not unity and must follow the128-frame clipper-reference metadata calendar; undelayed/unity gain premises are falsified. Float clip/postmultiply/core-gain reconstruction and observer/no-observer comparison are checked separately. Actual SDK wrapper Output/Mix reconstruction is exact only conditional on observed wet/dry/AG timelines. This is not an independent AG or whole-chain fidelity oracle.','limitations':['Single seeded8192-frame stereo diagnostic at48k,37-frame callbacks; full startup, silence and tails retained.','Existing reference64/128 is bounded convergence/self-consistency, not independent proof of phase or ideal reconstruction.','Reference uses shared Float softClip and .49/support128; knee interpolation at delayed64 is inherited ABI, not newly proven.','Postclip fixed gain is applied before delayed dynamic core gain; reference applies that fixed gain to all samples while actual sleep gate can bypass it, so silence/quiet-floor differences remain.','Product32 is a declared representation of standalone core; no product latency changed, raw and analytical96 are distinct.','Conditional wrapper evidence reuses030 actual compiled planned outputs; BALANCED/050 optional observations omitted to keep bounded scope.','Shifted knee17 negative control passes the engineering screen; this is a retained weak-witness failure, not proof of metadata phase.','No CPU, hearing, MPC hardware, upstream compressor alias removal or production qualification claim.','No reusable infrastructure added; existing DSP Lab reference/provenance/workspace used.'],'artifact':str(O/'records.npz'),'runnable_artifact':str(A/'run.py')};write_json(A/'result.json',r);print(json.dumps({'checks':checks,'wrapper':wrapper,'failures':len(failures)},indent=2))
