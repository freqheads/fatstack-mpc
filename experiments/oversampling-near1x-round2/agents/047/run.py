from pathlib import Path
import ctypes,subprocess,sys,json,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-047');I=P/'dsp-lab/src/dsp_lab/include/dsp_lab';I.mkdir(parents=True,exist_ok=True)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',I/'runtime_fir_f32.hpp')
source=r'''#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
using namespace dsp_lab::runtime;
extern "C" void render(const float*x,float*full,float*cheap,float*restored,float*negative,float*selected,int n,int f,float knee,double gain,unsigned long long*c){
 int t=32*f+1;std::vector<double>b(t);double s=0,pi=acos(-1.);for(int j=0;j<t;++j){double z=j-16*f,fc=.46/f;b[j]=(z==0?2*fc:sin(2*pi*fc*z)/(pi*z))*(.42-.5*cos(2*pi*j/(t-1))+.08*cos(4*pi*j/(t-1)));s+=b[j];}
 std::vector<float>u(t),d(t),composite(65,0),clip(n);double ul=0;for(int j=0;j<t;++j){d[j]=float(b[j]/s);u[j]=float(b[j]/s*f);}for(int phase=0;phase<f;++phase){double l=0;for(int j=phase;j<t;j+=f)l+=abs(double(u[j]));ul=std::max(ul,l);}for(int k=0;k<65;++k){double v=0;for(int j=0;j<t;++j){int z=k*f-j;if(z>=0&&z<t)v+=double(d[j])*u[z];}composite[k]=float(v);}
 PolyphaseFirF32<FirF32> up;up.configure(u,f,n);FirF32 down;down.configure(d,n*f,f);std::vector<float>hi(n*f);up.process(x,hi.data(),n);for(float&v:hi)v=softClip(v,knee);down.process(hi.data(),full,n*f);
 for(int j=0;j<n;++j)clip[j]=softClip(x[j],knee);FirF32 route;route.configure(composite,n);route.process(clip.data(),cheap,n);
 int event=n/2;std::vector<float>discard(64);for(int warm:{64,32}){route.reset();route.process(clip.data()+event-warm,discard.data(),warm);float*out=warm==64?restored:negative;std::copy(cheap,cheap+event,out);route.process(clip.data()+event,out+event,n-event);}
 // The selected rate remains the caller's f ceiling; cheap path uses its own composite response.
 for(int j=0;j<n;++j){double a=0;for(int k=std::max(0,j-64);k<=j;++k)a=std::max(a,abs(double(x[k])));bool identity=a*ul<=knee;selected[j]=identity?cheap[j]:full[j];if(identity)++c[0];if(restored[j]!=cheap[j])++c[1];if(negative[j]!=cheap[j])++c[2];full[j]=float(full[j]*gain);cheap[j]=float(cheap[j]*gain);restored[j]=float(restored[j]*gain);negative[j]=float(negative[j]*gain);selected[j]=float(selected[j]*gain);}
}
'''
(A/'probe.cpp').write_text(source)
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I'+str(get_include())]
cmd=base+['-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');up=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');lib.render.argtypes=[fp]*6+[ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_double,up]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);j=np.arange(n)
data={'quiet':signals.tone(t,997.3,.1),'near_knee':signals.tone(t,977.1,.92),'hot_hf':signals.tone(t,22500,1.5),'two_tone':signals.tone(t,7311.7,.9)+signals.tone(t,13907.3,.9),'impulse':np.where(j==4090,8.,0.),'hot_then_quiet':np.where(j<4100,signals.tone(t,17013.7,3),signals.tone(t,331.7,.01)),'alternating':np.where(j%2,8.,-8.)}
rows=[];raw={}
for name,v in data.items():
 x=np.array(v,np.float32);x[:512]=0;x[-1024:]=0
 for f in [2,4,8]:
  arrays=[np.empty(n,np.float32) for _ in range(5)];c=np.zeros(3,np.uint64);lib.render(x,*arrays,n,f,.9,4.,c)
  def score(y):return study.score(np.column_stack([arrays[0],arrays[0]]),np.column_stack([y,y]),48000)
  rows.append({'name':name,'ceiling':f,'cheap_metrics':score(arrays[1]),'selected_metrics':score(arrays[4]),'history64_unequal':int(c[1]),'history32_unequal':int(c[2]),'eligible_frames':int(c[0])})
  raw[f'{name}_{f}_input']=x
  for key,y in zip(['full','cheap','restore64','negative32','selected'],arrays):raw[f'{name}_{f}_{key}']=y
np.savez(P/'records.npz',**raw)
summary={'records':len(rows),'cheap_screen_passes':sum(r['cheap_metrics']['screen_pass'] for r in rows),'selected_screen_passes':sum(r['selected_metrics']['screen_pass'] for r in rows),'replay64_unequal_words':sum(r['history64_unequal'] for r in rows),'replay32_unequal_words':sum(r['history32_unequal'] for r in rows),'eligible_frames':sum(r['eligible_frames'] for r in rows),'total_frames':len(rows)*n}
write_json(A/'result.json',{'worker_id':'047','question':'Filtered1x nonlinear-residual route with bounded eligibility, state reconstruction and ceilings','kind':'experiment','status':'isolated_tested_no_promotion','method':'Native AppleARM64 Float FIRs and actual scaled tanh. New vs018: collapse D U clip(x) into ceiling-specific base-rate65tap composite FIR. Full-history L1*knee guard selects linear-eligible frames; full nonlinear remains reference.64sample replay primes composite path atmidrecord. Seven complete8192frame probes×2/4/8, constantknee.9,gain4.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'scalar_results':summary,'cases':rows,'hashes':{'recipe':sha256(A/'run.py'),'source':sha256(A/'probe.cpp'),'plan':sha256(A/'PLAN.md'),'library':sha256(P/'probe.dylib'),'records':sha256(P/'records.npz'),'fir':sha256(I/'runtime_fir_f32.hpp'),'prior002':sha256(A.parent/'002/result.json'),'prior018':sha256(A.parent/'018/result.json')},'candidate_path':str(P/'probe.dylib'),'conclusion':'Composite filtered base-rate route requires strict history eligibility; unrestricted nonlinear relocation retains018failures.64sample replay restores actual path state in bounded tests. No integrated controller or totalCPU claim.','limits':['Isolated clipper, not actual SDK/integrated CMSIS/SIMD/state graph. Bothreferenceandcheap paths run in audit; no savedCPU inference.','Composite coefficient/MAC rounding differs from two-stage original even in identity regions; engineering screens not universal exactness.','Fullhistory eligibility scans64samples; no allocation-freecheapdetector integration or controlautomation proof.','Constant knee and gain only. Numerical engineering gates not hearingthresholds.','003 independentreference not rerendered; no new quality-over1x claim.002HFrawresidual and018nonlinearrelocation failures remain retained.','Duplicatedmono stereo scores not independentstereo coverage.','Existing001 private DSP Lab FIR API reused unchanged; no newgenericAPI or patch. No timings/MPC/listening.']})
print(json.dumps(summary))
