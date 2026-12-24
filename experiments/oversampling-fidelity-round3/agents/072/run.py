from pathlib import Path
import numpy as np, scipy.signal as ss, ctypes, subprocess, json, hashlib
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r3-072'); inc=P/'dsp-lab/src/dsp_lab/include'
up=ss.firwin(65,.46,window='blackman'); dn=ss.firwin(64,.46,window='blackman')
f=np.linspace(0,1,1025);target=np.where(f<=.42,1/np.cos(np.pi*f/2),np.where(f<.50,(.50-f)/.08/np.cos(np.pi*f/2),0));target[-1]=0
corr=ss.firwin2(64,f,target,window='blackman');corr/=corr.sum()
def arr(a):return ','.join(format(float(v),'.17g') for v in a)
src='''#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_adaa1.hpp>
#include <vector>
#include <cmath>
static double F(double x,double k){double a=std::abs(x);if(a<=k)return .5*x*x;double s=1-k;if(s<=0)return .5*k*k+k*(a-k);return .5*k*k+k*(a-k)+s*s*dsp_lab::runtime::logCoshStable((a-k)/s);}
extern "C" double primitive(double x,double k){return F(x,k);}
extern "C" void render(const double* in,const double* knees,double* out,int n,int mode){
std::vector<double> u={UP},d=mode==2?std::vector<double>{CORR}:std::vector<double>{DN};for(auto&v:u)v*=2;
dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64> up;dsp_lab::runtime::FirF64 down;up.configure(u,2,1);down.configure(d,2,2);double prev=0;
for(int j=0;j<n;j++){double h[2],o;up.process(in+j,h,1);for(int i=0;i<2;i++){double x=h[i],k=knees[j];h[i]=mode?dsp_lab::runtime::adaaFirst(x,prev,[k](double a){return F(a,k);},[k](double a){return double(dsp_lab::runtime::softClip(float(a),float(k)));}):dsp_lab::runtime::softClip(float(x),float(k));prev=x;}down.process(h,&o,2);out[j]=o;}}
'''.replace('UP',arr(up)).replace('CORR',arr(corr)).replace('DN',arr(dn))
(A/'adapter.cpp').write_text(src)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),'-I'+str(get_include()),'-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'candidate.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'candidate.dylib'));v=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.render.argtypes=[v,v,v,ctypes.c_int,ctypes.c_int];lib.primitive.argtypes=[ctypes.c_double,ctypes.c_double];lib.primitive.restype=ctypes.c_double
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[v,np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS'),v,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
def render(x,k,m):
 y=np.empty_like(x);lib.render(x,k,y,len(x),m);return y
def reference(x,k,factor):
 y=np.empty_like(x);ref.reference(x,k.astype(np.float32),y,len(x),factor,128,.49);return y
def rms(x):return float(20*np.log10(max(np.sqrt(np.mean(x*x)),1e-30)))
n=4096;t=np.arange(n)/48000;freq=[];fail=[];hashes={};rows=[]
for hz in [1000,10000,20000]:
 x=.001*np.sin(2*np.pi*hz*t);k=np.full(n,.95);basis=np.exp(-2j*np.pi*hz*t[1024:3072]);den=np.sum(x[1024:3072]*basis)
 for m in [1,2]:
  y=render(x,k,m);r=np.sum(y[1024:3072]*basis)/den*np.exp(2j*np.pi*hz*32/48000);g=float(20*np.log10(abs(r)));p=float(np.angle(r));freq.append(dict(hz=hz,mode=m,gain_db=g,phase_error_rad=p));
  if abs(g)>.1 or abs(p)>.01:fail.append(dict(test='linear',hz=hz,mode=m,gain_db=g,phase_error_rad=p))
for name,x in [('linear20k',.001*np.sin(2*np.pi*20000*t)),('hot997',1.5*np.sin(2*np.pi*997*t)),('hot20k',1.5*np.sin(2*np.pi*20000*t)),('two_tone',.9*np.sin(2*np.pi*7139*t)+.9*np.sin(2*np.pi*11003*t)),('impulse',np.where(np.arange(n)==512,1.5,0.))]:
 x=np.ascontiguousarray(x);x[:512]=0;x[-512:]=0;k=np.full(n,.95);r=reference(x,k,128);r64=reference(x,k,64);base=np.sign(x)*np.where(abs(x)<=.95,abs(x),.95+.05*np.tanh((abs(x)-.95)/.05));base=np.pad(base,(128,0));rr=np.pad(r,(0,128));b=rms(base-rr)
 for m in [1,2]:
  y=render(x,k,m);yy=np.pad(y,(96,32));e=rms(yy-rr);record=dict(name=name,mode=m,residual_dbfs=e,base1_residual_dbfs=b,improvement_db=b-e,reference64_128_rms_dbfs=rms(r-r64),peak=float(np.max(abs(y))),finite=bool(np.isfinite(y).all()));rows.append(record)
  if e>-80:fail.append(dict(test='whole_record_minus80',**record))
 hashes[name]=hashlib.sha256(x.tobytes()).hexdigest()
 with audio_workspace() as w:
  np.savez(w/'records.npz',input=x,reference128=r,reference64=r64,candidate=render(x,k,2));hashes[name+'_disposable_records']=sha256(w/'records.npz')
# Explicit boundary cancellation and time-varying knee diagnostics, no pass claim.
diag=[]
for knee in [.9,.95,.999999,1.]:
 x=np.ascontiguousarray(np.linspace(-2,2,n));k=np.full(n,knee);y=render(x,k,2);diag.append(dict(knee=knee,finite=bool(np.isfinite(y).all()),peak=float(np.max(abs(y)))))
k=np.where(np.arange(n)%17<8,.9,1.).astype(float);x=1.3*np.sin(2*np.pi*997*t);y=render(x,k,2);diag.append(dict(knee='17-sample .9/1 switch',finite=bool(np.isfinite(y).all()),peak=float(np.max(abs(y))),qualification='unqualified current-knee frozen antiderivatives'))
result=dict(worker_id='072',question='Changed explicitly delay-budgeted actual shifted-tanh ADAA with inverse-cos downfilter correction',kind='prototype_falsification',status='rejected_for_promotion',method=json.loads((A/'PLAN.json').read_text()),commands=[cmd,['/private/tmp/fatstack-1.3-release-venv/bin/python',str(A/'run.py')]],hashes={'source':sha256(A/'adapter.cpp'),'runner':sha256(A/'run.py'),'plan':sha256(A/'PLAN.json'),'binary':sha256(P/'candidate.dylib'),'shared_adaa':sha256(inc/'dsp_lab/runtime_adaa1.hpp'),'shared_fir':sha256(Path(get_include())/'dsp_lab/runtime_fir.hpp'),'shared_curve':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'reference_binary':sha256(Path('/private/tmp/fatstack-r2-003/reference.dylib')),'inputs_and_disposable_records':hashes},scalar_metrics={'analytic_delay_frames':32,'linear':freq,'whole_records':rows,'knee_diagnostics':diag,'failure_count':len(fail)},failures=fail,conclusion='Even-length down FIR analytically removes prior extra quarter-frame delay. Prospective inverse-cos correction changes pass response but retained whole-record tests fail; no product acceptance.',limitations=['Isolated clipper only; no upstream compressor, complete original stereo or state automation qualification.','Finite-kernel reference uses different .49 cutoff and128-frame delay; convergence recorded, not absolute truth.','Analytic F is not exact integral of Float/FMA/MAX implementation; plateau and cancellation remain semantic differences.','Dynamic-knee diagnostics establish finiteness only, not transition correctness.','No CPU timing, speed, listening, hardware execution or promotion.'],artifact_path=str(A/'run.py'))
write_json(A/'result.json',result);print(json.dumps({'failures':len(fail),'linear':freq,'quality':rows}))
